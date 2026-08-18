from django.shortcuts import render
from .services.identificador import identificar_tipo
from .services.payroll import extrair_payroll
from .services.time_card import extrair_time_card
from django.http import JsonResponse, HttpResponse
from openpyxl import Workbook
import json
import threading
import uuid
from openpyxl.styles import PatternFill, Font, Border, Side
from openpyxl.utils import get_column_letter
from datetime import datetime, timedelta
import fitz
# Create your views here.

transcricoes = {}

def upload_documento(request):
    return render(request, "upload.html")


# =========================================================
# NOVA API
# =========================================================

def processar_transcricao(transcricao_id, arquivo_bytes, tipo_informado):

    try:
        from django.core.files.uploadedfile import SimpleUploadedFile

        arquivo = SimpleUploadedFile(
            "documento.pdf",
            arquivo_bytes,
            content_type="application/pdf"
        )

        tipo_detectado = identificar_tipo(arquivo)

        transcricoes[transcricao_id]["tipo"] = tipo_detectado

        if tipo_detectado == "PAYROLL":

            resultado = extrair_payroll(arquivo)

        elif tipo_detectado == "TIME-CARD":

            resultado = extrair_time_card(arquivo)

        else:

            transcricoes[transcricao_id]["status"] = "failed"

            transcricoes[transcricao_id]["error"] = (
                "Tipo de documento não identificado"
            )

            return

        transcricoes[transcricao_id]["status"] = "completed"

        transcricoes[transcricao_id]["value"] = resultado

    except Exception as erro:

        print("❌ Erro na transcrição.")

        transcricoes[transcricao_id]["status"] = "failed"

        transcricoes[transcricao_id]["error"] = (
            "Erro ao processar o documento."
        )


def criar_transcricao_api(request):

    if request.method != "POST":
        return JsonResponse(
            {"erro": "Método não permitido"},
            status=405
        )

    arquivo = request.FILES.get("arquivo")
    tipo = request.POST.get("tipo")

    #print("📌 Tipo recebido pelo POST:", tipo)

    if tipo not in ["holerite", "cartao-ponto"]:
        return JsonResponse(
            {"erro": "Tipo de documento inválido."},
            status=400
        )

    if not arquivo:
        return JsonResponse(
            {"erro": "Nenhum arquivo enviado"},
            status=40
        )

    # =========================
    # VALIDAÇÃO
    # =========================

    if not arquivo.name.lower().endswith(".pdf"):
        return JsonResponse(
            {"erro": "Apenas arquivos PDF são permitidos."},
            status=400
        )

    tamanho_maximo = 10 * 1024 * 1024

    if arquivo.size > tamanho_maximo:
        return JsonResponse(
            {"erro": "O arquivo excede o tamanho máximo de 10 MB."},
            status=400
        )

    arquivo.seek(0)

    cabecalho = arquivo.read(5)

    if cabecalho != b"%PDF-":
        return JsonResponse(
            {"erro": "O arquivo enviado não é um PDF válido."},
            status=400
        )

    try:

        documento = fitz.open(
            stream=arquivo.read(),
            filetype="pdf"
        )

        if documento.page_count == 0:
            documento.close()

            return JsonResponse(
                {"erro": "O PDF não possui páginas válidas."},
                status=400
            )

        documento.close()

    except Exception:

        return JsonResponse(
            {"erro": "O arquivo PDF está corrompido ou não pode ser lido."},
            status=400
        )

    arquivo.seek(0)



    arquivo_bytes = arquivo.read()

    transcricao_id = str(uuid.uuid4())

    transcricoes[transcricao_id] = {
        "id": transcricao_id,
        "tipo": tipo,
        "status": "processing",
        "value": None,
        "error": None
    }

    thread = threading.Thread(
        target=processar_transcricao,
        args=(transcricao_id, arquivo_bytes,tipo),
        daemon=True
    )

    thread.start()

    return JsonResponse(
        {
            "id": transcricao_id
        },
        status=202
    )


def consultar_transcricao_api(request, transcricao_id):

    transcricao = transcricoes.get(transcricao_id)

    if not transcricao:
        return JsonResponse(
            {"erro": "Transcrição não encontrada"},
            status=404
        )

    # =========================================================
    # GET — consultar transcrição
    # =========================================================

    if request.method == "GET":

        status_map = {
            "processing": "processando",
            "completed": "concluido",
            "failed": "erro"
        }

        return JsonResponse(
            {
                "id": transcricao["id"],
                "tipo": transcricao.get("tipo"),
                "status": status_map.get(
                    transcricao["status"],
                    transcricao["status"]
                ),
                "erro": transcricao.get("error"),
                "value": transcricao.get("value")
            },
            status=200
        )

    # =========================================================
    # PUT — salvar revisão
    # =========================================================

    if request.method == "PUT":

        try:
            dados = json.loads(request.body)

        except json.JSONDecodeError:

            return JsonResponse(
                {"erro": "JSON inválido"},
                status=400
            )

        transcricao["value"] = dados["value"]

        return JsonResponse(
            {
                "id": transcricao["id"],
                "status": "concluido",
                "value": transcricao["value"]
            },
            status=200
        )

    # =========================================================
    # MÉTODO NÃO PERMITIDO
    # =========================================================

    return JsonResponse(
        {"erro": "Método não permitido"},
        status=405
    )

def atualizar_transcricao_api(request, transcricao_id):

    if request.method != "PUT":
        return JsonResponse(
            {"erro": "Método não permitido"},
            status=405
        )

    transcricao = transcricoes.get(transcricao_id)

    if not transcricao:
        return JsonResponse(
            {"erro": "Transcrição não encontrada"},
            status=404
        )

    try:
        dados = json.loads(request.body)

    except json.JSONDecodeError:
        return JsonResponse(
            {"erro": "JSON inválido"},
            status=400
        )

    if transcricao["status"] != "completed":
        return JsonResponse(
            {
                "erro":
                "A transcrição ainda não foi concluída."
            },
            status=409
        )

 
    transcricao["value"] = dados.get("value")

    #print("🔥 VALOR SALVO NO PUT:")
    #print(transcricao["value"])

    #print("🔥 PAGES:")
    #print(transcricao["value"].get("pages", []))

    #if transcricao["value"].get("pages"):
        #print("🔥 PRIMEIRA PAGE:")
        #print(transcricao["value"]["pages"][0])

    return JsonResponse(
        {
            "id": transcricao["id"],
            "tipo": transcricao.get("tipo"),
            "status": "concluido",
            "erro": None,
            "value": transcricao["value"]
        },
        status=200
    )


#def exportar_xlsx(request):

def exportar_planilha_api(request, transcricao_id):

    
    if request.method != "GET":
        return JsonResponse(
            {"erro": "Método não permitido"},
            status=405
        )

    transcricao = transcricoes.get(transcricao_id)

    if not transcricao:
        return JsonResponse(
            {"erro": "Transcrição não encontrada"},
            status=404
        )

    dados = transcricao.get("value")

    if not dados:
        return JsonResponse(
            {"erro": "Transcrição ainda não possui resultado."},
            status=400
        )

    formato = request.GET.get("formato", "xlsx").lower()

    if formato not in ["xlsx", "csv", "json"]:
        return JsonResponse(
            {"erro": "Formato inválido."},
            status=400
        )

    pages = dados.get("pages", [])

    #print("🔥 EXPORTAÇÃO")
    #print("tipo:", transcricao.get("tipo"))
    #print("dados:", dados)
    #print("pages:", pages)

    #if pages:
     #   print("🔥 PRIMEIRA PAGE:", pages[0])

    payroll = any(
        "fields" in page
        for page in pages
    )

    time_card = any(
        "days" in page
        for page in pages
    )

    #print("🔥 payroll:", payroll)
    #print("🔥 time_card:", time_card)

    # =========================================================
    # JSON
    # =========================================================

    if formato == "json":

        resposta = JsonResponse(
            dados,
            status=200
        )

        resposta["Content-Disposition"] = (
            'attachment; filename="resultado.json"'
        )

        return resposta

    # =========================================================
    # CSV
    # =========================================================

    if formato == "csv":

        linhas = []

        # =====================================================
        # PAYROLL
        # =====================================================

        if payroll:

            linhas.append(
                "Página;Ano;Mês;Tipo;Código;Descrição;Referência;Valor"
            )

            for page in pages:

                for field in page.get("fields", []):

                    valores = [
                        page.get("page", ""),
                        page.get("year", ""),
                        page.get("month", ""),
                        "FIELD",
                        field.get("code", ""),
                        field.get("label", ""),
                        field.get("reference", ""),
                        field.get("value", "")
                    ]

                    valores = [
                        str(valor or "").replace('"', '""')
                        for valor in valores
                    ]

                    linhas.append(
                        ";".join(
                            f'"{valor}"'
                            for valor in valores
                        )
                    )

                for base in page.get("bases", []):

                    valores = [
                        page.get("page", ""),
                        page.get("year", ""),
                        page.get("month", ""),
                        "BASE",
                        "",
                        base.get("label", ""),
                        "",
                        base.get("value", "")
                    ]

                    valores = [
                        str(valor or "").replace('"', '""')
                        for valor in valores
                    ]

                    linhas.append(
                        ";".join(
                            f'"{valor}"'
                            for valor in valores
                        )
                    )

        # =====================================================
        # TIME CARD
        # =====================================================


        elif time_card:

            #print("🔥🔥🔥 ENTROU NO BLOCO XLSX TIME CARD")

            
            maior_quantidade = 0

            for page in pages:

                for day in page.get("days", []):

                    quantidade = len(
                        day.get("punches", [])
                    )

                    maior_quantidade = max(
                        maior_quantidade,
                        quantidade
                    )

            cabecalho = ["Data"]

            for i in range(
                1,
                maior_quantidade + 1
            ):

                if i % 2 == 1:

                    cabecalho.append(
                        f"Entrada {(i + 1) // 2}"
                    )

                else:

                    cabecalho.append(
                        f"Saída {i // 2}"
                    )

            linhas.append(
                ";".join(
                    f'"{str(valor).replace(chr(34), chr(34) * 2)}"'
                    for valor in cabecalho
                )
            )

            for page in pages:

                for day in page.get("days", []):

                    valores = [
                        day.get("date_raw", "")
                    ]

                    for punch in day.get(
                        "punches",
                        []
                    ):

                        valores.append(
                            punch.get(
                                "time_hhmm",
                                ""
                            )
                        )

                    while len(valores) < len(cabecalho):

                        valores.append("")

                    valores = [
                        str(valor or "").replace('"', '""')
                        for valor in valores
                    ]

                    linhas.append(
                        ";".join(
                            f'"{valor}"'
                            for valor in valores
                        )
                    )



        else:

            #print("🚨 CAIU NO ELSE DO FORMATO")
            #print("payroll =", payroll)
            #print("time_card =", time_card)

            return JsonResponse(
                {
                    "erro":
                    "Formato de documento não reconhecido."
                },
                status=400
            )

        conteudo = (
            "\ufeff"
            + "\n".join(linhas)
        )

        resposta = HttpResponse(
            conteudo,
            content_type="text/csv; charset=utf-8"
        )

        resposta["Content-Disposition"] = (
            'attachment; filename="resultado.csv"'
        )

        return resposta


    # =========================================================
    # XLSX
    # =========================================================

    workbook = Workbook()

    sheet = workbook.active
    sheet.title = "Resultado"


    # =========================================================
    # ESTILOS
    # =========================================================

    header_fill = PatternFill(
        fill_type="solid",
        fgColor="173772"
    )

    yellow_fill = PatternFill(
        fill_type="solid",
        fgColor="FFF3CD"
    )

    red_fill = PatternFill(
        fill_type="solid",
        fgColor="F8D7DA"
    )

    red_side = Side(
        style="thin",
        color="DC3545"
    )

    header_font = Font(
        bold=True,
        color="FFFFFF"
    )

    red_border = Border(
        left=red_side
    )

    # =========================================================
    # FUNÇÕES AUXILIARES
    # =========================================================

    def aplicar_cabecalho():

        for cell in sheet[1]:

            cell.fill = header_fill
            cell.font = header_font

    def linha_tem_interrogacao(linha):

        return any(
            "?" in str(cell.value or "")
            for cell in linha
        )

    def destacar_linha(
        numero_linha,
        vermelho=False,
        amarelo=False
    ):

        if vermelho:
            fill = red_fill
        elif amarelo:
            fill = yellow_fill
        else:
            return

        for cell in sheet[numero_linha]:

            cell.fill = fill

        if vermelho:

            sheet.cell(
                row=numero_linha,
                column=1
            ).border = red_border

    def parse_data(data_raw):

        try:
            return datetime.strptime(
                data_raw,
                "%d/%m/%Y"
            ).date()

        except (TypeError, ValueError):
            return None

    def parse_competencia(page):

        try:

            ano = int(page.get("year", ""))
            mes = int(page.get("month", ""))

            if not 1 <= mes <= 12:
                return None

            return ano, mes

        except (TypeError, ValueError):
            return None

    # =========================================================
    # PAYROLL
    # =========================================================

    if payroll:

        # =========================================================
        # LABELS DOS FIELDS
        # =========================================================

        labels_fields = []

        for page in pages:

            for field in page.get("fields", []):

                label = field.get("label", "")

                if label and label not in labels_fields:
                    labels_fields.append(label)


        # =========================================================
        # LABELS DAS BASES
        # =========================================================

        labels_bases = []

        for page in pages:

            for base in page.get("bases", []):

                label = base.get("label", "")

                if label and label not in labels_bases:
                    labels_bases.append(label)


        # =========================================================
        # CABEÇALHO
        # =========================================================

        cabecalho = [
            "Pág.",
            "Mês",
            "Ano"
        ]

        cabecalho.extend(labels_fields)

        cabecalho.extend(
            [
                f"Base - {label}"
                for label in labels_bases
            ]
        )

        sheet.append(cabecalho)


        # =========================================================
        # COMPETÊNCIAS
        # =========================================================

        competencias_legiveis = []

        for page in pages:

            competencia = parse_competencia(page)

            competencias_legiveis.append(
                competencia
            )


        ultimo_legivel = None


        # =========================================================
        # PÁGINAS
        # =========================================================

        for page_index, page in enumerate(pages):

            linha = [
                page.get("page", ""),
                page.get("month", ""),
                page.get("year", "")
            ]


            # =====================================================
            # FIELDS
            # =====================================================

            valores_fields = {}

            for field in page.get("fields", []):

                label = field.get("label", "")

                if label:

                    valores_fields[label] = field.get(
                        "value",
                        ""
                    )


            for label in labels_fields:

                linha.append(
                    valores_fields.get(label, "")
                )


            # =====================================================
            # BASES
            # =====================================================

            valores_bases = {}

            for base in page.get("bases", []):

                label = base.get("label", "")

                if label:

                    valores_bases[label] = base.get(
                        "value",
                        ""
                    )


            for label in labels_bases:

                linha.append(
                    valores_bases.get(label, "")
                )


            # =====================================================
            # ADICIONA LINHA
            # =====================================================

            sheet.append(linha)

            numero_linha = sheet.max_row


            # =====================================================
            # PÁGINA VAZIA
            # =====================================================

            pagina_vazia = (
                len(page.get("fields", [])) == 0
                and len(page.get("bases", [])) == 0
            )


            tem_interrogacao = linha_tem_interrogacao(
                sheet[numero_linha]
            )


            # =====================================================
            # MÊS NÃO SEQUENCIAL
            # =====================================================

            competencia_atual = (
                competencias_legiveis[page_index]
            )

            mes_nao_sequencial = False

            if competencia_atual is not None:

                if ultimo_legivel is not None:

                    ano_anterior, mes_anterior = (
                        ultimo_legivel
                    )

                    ano_atual, mes_atual = (
                        competencia_atual
                    )

                    if mes_anterior == 12:

                        esperado = (
                            ano_anterior + 1,
                            1
                        )

                    else:

                        esperado = (
                            ano_anterior,
                            mes_anterior + 1
                        )

                    if competencia_atual != esperado:

                        mes_nao_sequencial = True

                ultimo_legivel = competencia_atual


            # =====================================================
            # DESTAQUE
            # =====================================================

            if mes_nao_sequencial:

                destacar_linha(
                    numero_linha,
                    vermelho=True
                )

            elif pagina_vazia or tem_interrogacao:

                destacar_linha(
                    numero_linha,
                    amarelo=True
                )


        # =========================================================
        # LARGURA DAS COLUNAS
        # =========================================================

        sheet.column_dimensions["A"].width = 10
        sheet.column_dimensions["B"].width = 10
        sheet.column_dimensions["C"].width = 10

        for coluna in range(
            4,
            len(cabecalho) + 1
        ):

            letra = get_column_letter(coluna)

            sheet.column_dimensions[
                letra
            ].width = 18

    # =========================================================
    # TIME CARD
    # =========================================================

    elif time_card:

        maior_quantidade = 0

        for page in pages:

            for day in page.get("days", []):

                quantidade = len(
                    day.get("punches", [])
                )

                maior_quantidade = max(
                    maior_quantidade,
                    quantidade
                )

        cabecalho = ["Data"]

        for i in range(
            1,
            maior_quantidade + 1
        ):

            if i % 2 == 1:

                cabecalho.append(
                    f"Entrada {(i + 1) // 2}"
                )

            else:

                cabecalho.append(
                    f"Saída {i // 2}"
                )

        sheet.append(cabecalho)

        ultimo_dia_legivel = None

        for page in pages:

            for day in page.get("days", []):

                linha = [
                    day.get("date_raw", "")
                ]

                punches = day.get(
                    "punches",
                    []
                )

                for punch in punches:

                    linha.append(
                        punch.get(
                            "time_hhmm",
                            ""
                        )
                    )

                while len(linha) < len(cabecalho):

                    linha.append("")

                sheet.append(linha)

                numero_linha = sheet.max_row

                # =================================================
                # BATIDAS ÍMPARES
                # =================================================

                batidas_impares = (
                    len(punches) % 2 != 0
                )

                # =================================================
                # ? NA LINHA
                # =================================================

                tem_interrogacao = linha_tem_interrogacao(
                    sheet[numero_linha]
                )

                # =================================================
                # DATA NÃO SEQUENCIAL
                # =================================================

                data_atual = parse_data(
                    day.get("date_raw", "")
                )

                data_nao_sequencial = False

                if data_atual is not None:

                    if ultimo_dia_legivel is not None:

                        esperado = (
                            ultimo_dia_legivel
                            + timedelta(days=1)
                        )

                        if data_atual != esperado:

                            data_nao_sequencial = True

                    ultimo_dia_legivel = data_atual

                # =================================================
                # DESTAQUE
                # =================================================

                if data_nao_sequencial:

                    destacar_linha(
                        numero_linha,
                        vermelho=True
                    )

                elif (
                    batidas_impares
                    or tem_interrogacao
                ):

                    destacar_linha(
                        numero_linha,
                        amarelo=True
                    )

        sheet.column_dimensions[
            "A"
        ].width = 15

        for coluna in range(
            2,
            len(cabecalho) + 1
        ):

            letra = get_column_letter(coluna)

            sheet.column_dimensions[
                letra
            ].width = 15

    # =========================================================
    # FORMATO NÃO RECONHECIDO
    # =========================================================

    else:

        return JsonResponse(
            {
                "erro":
                "Formato de documento não reconhecido."
            },
            status=400
        )

    # =========================================================
    # CABEÇALHO
    # =========================================================

    aplicar_cabecalho()

    # =========================================================
    # RESPOSTA
    # =========================================================

    resposta = HttpResponse(
        content_type=(
            "application/vnd.openxmlformats-officedocument."
            "spreadsheetml.sheet"
        )
    )

    resposta["Content-Disposition"] = (
        'attachment; filename="resultado.xlsx"'
    )

    workbook.save(resposta)

    return resposta

def healthz(request):
    return JsonResponse(
        {"status": "ok"},
        status=200
    )

def transcricao_api(request, transcricao_id):
    if request.method == "GET":
        return consultar_transcricao_api(
            request,
            transcricao_id
        )

    if request.method == "PUT":
        return atualizar_transcricao_api(
            request,
            transcricao_id
        )

    return JsonResponse(
        {"erro": "Método não permitido"},
        status=405
    )