from django.shortcuts import render
from .services.identificador import identificar_tipo
from .services.payroll import extrair_payroll
from .services.time_card import extrair_time_card
from django.http import JsonResponse
from django.http import JsonResponse, HttpResponse
from openpyxl import Workbook
import json
# Create your views here.

def upload_documento(request):
    return render(request, "upload.html")


def transcrever_api(request):

    if request.method != "POST":
        return JsonResponse(
            {"erro": "Método não permitido"},
            status=405
        )

    arquivo = request.FILES.get("arquivo")

    if not arquivo:
        return JsonResponse(
            {"erro": "Nenhum arquivo enviado"},
            status=400
        )

    # =========================
    # VALIDAÇÃO DO UPLOAD
    # =========================

    # Extensão
    if not arquivo.name.lower().endswith(".pdf"):
        return JsonResponse(
            {"erro": "Apenas arquivos PDF são permitidos."},
            status=400
        )

    # Tamanho máximo: 10 MB
    tamanho_maximo = 10 * 1024 * 1024

    if arquivo.size > tamanho_maximo:
        return JsonResponse(
            {"erro": "O arquivo excede o tamanho máximo de 10 MB."},
            status=400
        )

    # Verificar se é realmente um PDF
    arquivo.seek(0)

    cabecalho = arquivo.read(5)

    if cabecalho != b"%PDF-":
        return JsonResponse(
            {"erro": "O arquivo enviado não é um PDF válido."},
            status=400
        )

    arquivo.seek(0)

    print(f"\n📄 Arquivo: {arquivo.name}")

    tipo = identificar_tipo(arquivo)

    print(f"🔎 Tipo: {tipo}")

    if tipo == "PAYROLL":
        resultado = extrair_payroll(arquivo)

    elif tipo == "TIME-CARD":
        resultado = extrair_time_card(arquivo)

    else:
        return JsonResponse(
            {
                "erro": "Tipo de documento não identificado"
            },
            status=400
        )

    return JsonResponse(resultado, safe=False)

def exportar_xlsx(request):

    if request.method != "POST":
        return JsonResponse(
            {"erro": "Método não permitido"},
            status=405
        )

    try:
        dados = json.loads(request.body)

    except json.JSONDecodeError:
        return JsonResponse(
            {"erro": "JSON inválido"},
            status=400
        )

    workbook = Workbook()

    # Remove a planilha padrão
    sheet = workbook.active
    sheet.title = "Resultado"

    # Cabeçalho
    sheet.append([
        "Página",
        "Ano",
        "Mês",
        "Código",
        "Descrição",
        "Referência",
        "Valor"
    ])

    # Dados
    for page in dados.get("pages", []):

        if "fields" not in page:
            continue

        for field in page["fields"]:

            sheet.append([
                page.get("page", ""),
                page.get("year", ""),
                page.get("month", ""),
                field.get("code", ""),
                field.get("label", ""),
                field.get("reference", ""),
                field.get("value", "")
            ])

    # Ajusta largura das colunas
    larguras = {
        "A": 10,
        "B": 10,
        "C": 10,
        "D": 15,
        "E": 40,
        "F": 15,
        "G": 20
    }

    for coluna, largura in larguras.items():
        sheet.column_dimensions[coluna].width = largura

    # Cria resposta HTTP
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