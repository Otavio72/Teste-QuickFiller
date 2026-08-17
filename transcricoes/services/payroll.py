import fitz
import io
from PIL import Image
import pytesseract
import re
import os

PAYROLL_INDICADORES_PRINCIPAIS  = [
    "FICHAFINANCEIRA",
    "DECLARAÇÃOREMUNERAÇÃO",
    "FOLHADEPAGAMENTO",
    "DEMONSTRATIVODEPAGAMENTO",
    "RECIBODEPAGAMENTO",
]

PAYROLL_INDICADORES_SECUNDARIOS = [
    "REMUNERACAOMES",
    "BASEDECALCULODOINSS",
    "BASEDECALCULODOIRF",
    "BASEDECALCULODOFGTS",
    "VALORDOFGTS",
    "SALARIOLIQUIDONOMES",
    "TOTALDESCONTOS",
    "TOT.RENDIMENTOS",
]

#padrao_mes = re.compile(
 #   r"\b[A-ZÇÃÉÊÔ]{3,12}/\d{4}\b"
#)

def converter_payroll_json(bloco, competencia, pagina):

    mes, ano = competencia.split("/")

    linhas = [
        linha.strip()
        for linha in bloco.splitlines()
        if linha.strip()
    ]

    fields = []

    for i, linha in enumerate(linhas):

        # ==================================================
        # DOC 2
        # ==================================================
        # Valor
        # Código
        # Descrição
        #
        # Ex:
        # 3.059,94
        # 010
        # VENCIMENTO PADRAO-VP

        if re.fullmatch(r"\d{3,4}", linha):

            codigo = linha

            if i > 0 and i + 1 < len(linhas):

                valor = linhas[i - 1]
                descricao = linhas[i + 1]

                if re.fullmatch(
                    r"-?\d{1,3}(?:\.\d{3})*,\d{2}",
                    valor
                ):

                    fields.append({
                        "code": codigo,
                        "label": descricao,
                        "reference": "",
                        "value": valor
                    })

                    continue

        # ==================================================
        # DOC 3
        # ==================================================
        # Código + descrição
        # Referência
        # Valor
        #
        # Ex:
        # 0105 Dias Trabalhados
        # 30,00
        # 1.678,61

        match = re.match(
            r"^([A-Z0-9/]+)\s+(.+)$",
            linha
        )

        if match:

            codigo = match.group(1)
            descricao = match.group(2).strip()

            if not (
                codigo.isdigit()
                or codigo.startswith("/")
            ):
                continue

            referencia = ""
            valor = ""

            if i + 1 < len(linhas):

                proxima = linhas[i + 1]

                if re.fullmatch(
                    r"-?\d{1,3}(?:\.\d{3})*,\d{2}",
                    proxima
                ):
                    referencia = proxima

            if i + 2 < len(linhas):

                seguinte = linhas[i + 2]

                if re.fullmatch(
                    r"-?\d{1,3}(?:\.\d{3})*,\d{2}",
                    seguinte
                ):
                    valor = seguinte

            if referencia or valor:

                fields.append({
                    "code": codigo,
                    "label": descricao,
                    "reference": referencia,
                    "value": valor
                })

    return {
        "page": pagina,
        "year": ano,
        "month": mes,
        "fields": fields,
        "bases": []
    }

CORRECOES_MESES = {
    "EZEMBRO": "DEZEMBRO",
    "ETEMBRO": "SETEMBRO",
    "ETEMBRO": "SETEMBRO",
    "UTUBRO": "OUTUBRO",
    "OVEMBRO": "NOVEMBRO",
    "DEZEMBR": "DEZEMBRO",
    "GOSTO": "AGOSTO",
    "ULHO": "JULHO",
    "UNHO": "JUNHO",
    "AIO": "MAIO",
    "BRIL": "ABRIL",
    "ARCO": "MARCO",
    "ANEIRO": "JANEIRO",
    "JAN": "01",
    "FEV": "02",
    "MAR": "03",
    "ABR": "04",
    "MAI": "05",
    "JUN": "06",
    "JUL": "07",
    "AGO": "08",
    "SET": "09",
    "OUT": "10",
    "NOV": "11",
    "DEZ": "12",
    "JANEIRO": "01",
    "FEVEREIRO": "02",
    "MARCO": "03",
    "MARÇO": "03",
    "ABRIL": "04",
    "MAIO": "05",
    "JUNHO": "06",
    "JULHO": "07",
    "AGOSTO": "08",
    "SETEMBRO": "09",
    "OUTUBRO": "10",
    "NOVEMBRO": "11",
    "DEZEMBRO": "12",

}



def extrair_competencia_ocr(texto):

    padrao = re.compile(
    r"\b("
    r"JANEIRO|ANEIRO|"
    r"FEVEREIRO|EVEREIRO|"
    r"MARÇO|MARCO|ARÇO|ARCO|"
    r"ABRIL|BRIL|"
    r"MAIO|AIO|"
    r"JUNHO|UNHO|"
    r"JULHO|ULHO|"
    r"AGOSTO|GOSTO|"
    r"SETEMBRO|ETEMBRO|"
    r"OUTUBRO|UTUBRO|"
    r"NOVEMBRO|OVEMBRO|"
    r"DEZEMBRO|EZEMBRO"
    r")"
    r"/\d{4}\b"
    r"|"
    r"\b\d{1,2}/\d{4}\b",
    re.IGNORECASE
)

    match = padrao.search(texto)

    if not match:
        return None

    return corrigir_competencia(
        match.group(0)
    )

def extrair_lancamentos_ocr(bloco):

    linhas = bloco.splitlines()

    lancamentos = []

    padrao = re.compile(
        r"^(.*?)\s+"
        r"(\d{1,3}(?:\.\d{3})*,\d{2})\s+"
        r"(.*?)\s+"
        r"(\d{1,3}(?:\.\d{3})*,\d{2})$"
    )

    for linha in linhas:

        linha = linha.strip()

        if not linha:
            continue

        resultado = padrao.match(linha)

        if not resultado:
            continue

        descricao_provento = resultado.group(1).strip()
        valor_provento = resultado.group(2).strip()

        descricao_desconto = resultado.group(3).strip()
        valor_desconto = resultado.group(4).strip()

        lancamentos.append({
            "tipo": "PROVENTO",
            "descricao": descricao_provento,
            "valor": valor_provento
        })

        lancamentos.append({
            "tipo": "DESCONTO",
            "descricao": descricao_desconto,
            "valor": valor_desconto
        })

    return lancamentos


def extrair_lancamentos2(bloco):

    linhas = bloco.splitlines()

    lancamentos = []

    for i, linha in enumerate(linhas):

        resultado = re.match(
            r"^\s*(\d+)\s+(.+?)\s*$",
            linha
        )

        if not resultado:
            continue

        codigo = resultado.group(1)
        descricao = resultado.group(2).strip()

        if i + 2 >= len(linhas):
            continue

        referencia = linhas[i + 1].strip()
        valor = linhas[i + 2].strip()

        lancamento = {
            "codigo": codigo,
            "descricao": descricao,
            "referencia": referencia,
            "valor": valor
        }

        lancamentos.append(lancamento)

    return lancamentos

def extrair_lancamentos(bloco):

    linhas = bloco.splitlines()

    lancamentos = []

    for i, linha in enumerate(linhas):

        resultado = re.match(
            r"^\s*(\d+)\s*$",
            linha
        )

        if not resultado:
            continue

        codigo = resultado.group(1)

        if i == 0 or i + 1 >= len(linhas):
            continue

        valor = linhas[i - 1].strip()
        descricao = linhas[i + 1].strip()

        lancamento = {
            "codigo": codigo,
            "descricao": descricao,
            "valor": valor
        }

        lancamentos.append(lancamento)

    return lancamentos

def corrigir_competencia(competencia):

    competencia = competencia.strip().upper()

    # Formato: JUN-17
    if "-" in competencia:
        mes, ano = competencia.split("-", 1)
        mes = CORRECOES_MESES.get(
            mes,
            mes
        )
        ano = "20" + ano
        return f"{mes}/{ano}"

    # Formato: JUNHO/2019 ou 12/2019
    if "/" in competencia:

        mes, ano = competencia.split("/", 1)

        mes = CORRECOES_MESES.get(
            mes,
            mes
        )
        return f"{mes}/{ano}"
    print(
        f"⚠️ Competência não reconhecida: {competencia}"
    )
    return competencia

lancamentos = []


def extrair_payroll(arquivo):
    arquivo.seek(0)
    lancamentos_ocr = []

    documento = fitz.open(
        stream=arquivo.read(),
        filetype="pdf"
    )

    caminho_saida = "payroll_debug.txt"
    texto_completo = ""

    with open(caminho_saida, "w", encoding="utf-8") as arquivo_txt:
        
        arquivo_txt.write("=" * 70 + "\n")
        arquivo_txt.write("📄 TRANSCRIÇÃO PAYROLL\n")
        arquivo_txt.write("=" * 70 + "\n")
        arquivo_txt.write(
            f"📑 Total de páginas: {len(documento)}\n"
        )

        for numero, pagina in enumerate(documento, start=1):

            print(
        f"🧪 TESTE — Página {numero} "
        f"| possui_indicador = {possui_indicador if 'possui_indicador' in locals() else 'ainda não calculado'}"
    )

            texto = pagina.get_text()

            

            texto_normalizado = texto.upper()

            texto_normalizado = re.sub(r"\s+", "", texto_normalizado)

            # Verifica se a página realmente possui
            # conteúdo relacionado a Payroll
            possui_indicador = False

            for indicador in PAYROLL_INDICADORES_PRINCIPAIS:
                if indicador in texto_normalizado:
                    possui_indicador = True
                    break

            if not possui_indicador:

                for indicador in PAYROLL_INDICADORES_SECUNDARIOS:
                    if indicador in texto_normalizado:
                        possui_indicador = True
                        break

            if not possui_indicador:

                print(
                    f"⚠️ Página {numero} sem indicadores "
                    "de Payroll. Tentando OCR..."
                )

                #texto = extrair_com_ocr(pagina)
                #texto = extrair_com_ocr_especial_doc1(pagina, numero)
                #texto = extrair_com_ocr_especial_doc4(pagina, numero)
                dados_ocr = extrair_com_ocr_especial_doc4(
                    pagina,
                    numero
                )

                if dados_ocr:
                    lancamentos_ocr.append(dados_ocr)
                    
                continue
        

            texto_completo += texto + "\n"
            #print(texto_completo)
        # FOR terminou aqui 👇
        print("🔥 lancamentos_ocr FINAL:", lancamentos_ocr)

        texto_normalizado = texto_completo.upper()

        #blocos = texto_normalizado.split("FOLHA NORMAL")

        print("\n")
        print("=" * 70)
        print("🔎 FOLHAS ENCONTRADAS")
        print("=" * 70)
        #print(f"Folhas encontradas: {len(blocos) - 1}")

        padrao_mes = re.compile(
    r"(?i)(?:MÊS|MES|MÊS/ANO|MES/ANO|PERÍODO|PERIODO|REFERENCIA|REFERÊNCIA)"
    r"\s*:?\s*\n?\s*"
    r"([A-Z]{3}\s*-\s*\d{2}|\d{2}\s*/\s*\d{4}|[A-ZÇÃÉÊÔ]+/\d{4})"
)

        competencias_encontradas = list(
            padrao_mes.finditer(texto_completo)
        )

        # Se não encontrou pelas palavras-chave,
        # tenta localizar diretamente datas vindas do OCR
        if not competencias_encontradas:

            padrao_ocr = re.compile(
                r"\b[A-ZÇÃÉÊÔ]{3,12}\s*/\s*\d{4}\b"
                )

            competencias_encontradas = list(
                padrao_ocr.finditer(texto_completo)
            )

        competencias = {}

        

        for indice, competencia in enumerate(competencias_encontradas):

            #mes = competencia.group(1).upper()

            mes = corrigir_competencia(
                competencia.group(1)
                if competencia.lastindex
                else competencia.group(0)
            )

            inicio = competencia.end()

            if indice + 1 < len(competencias_encontradas):
                fim = competencias_encontradas[indice + 1].start()
            else:
                fim = len(texto_completo)

            bloco = texto_completo[inicio:fim]

            if mes not in competencias:
                competencias[mes] = ""

            competencias[mes] += "\n" + bloco


            print("\n")
            print("=" * 70)
            print("🔎 COMPETÊNCIAS ENCONTRADAS")
            print("=" * 70)
            print(f"Competências encontradas: {len(competencias)}")


            for mes, bloco in competencias.items():

                print("\n" + "=" * 70)
                print(f"📅 COMPETÊNCIA: {mes}")
                print("=" * 70)

                #print(bloco)
                lancamentos = extrair_lancamentos(bloco)
                #lancamentos = extrair_lancamentos_doc3(bloco)
                if not lancamentos:
                    lancamentos = extrair_lancamentos2(bloco)

                arquivo_txt.write("\n\n")
                arquivo_txt.write("─" * 70 + "\n")
                arquivo_txt.write(f"📅 COMPETÊNCIA: {mes}")
                arquivo_txt.write("─" * 70 + "\n\n")

                for lancamento in lancamentos:

                    print(
                        f"{lancamento['codigo']} | "
                        f"{lancamento['descricao']} | "
                        f"{lancamento['valor']}"
                    )

                arquivo_txt.write(bloco.strip())

                arquivo_txt.write("\n")

        arquivo_txt.write("\n\n")
        arquivo_txt.write("=" * 70 + "\n")
        arquivo_txt.write("✅ FIM DA TRANSCRIÇÃO\n")
        arquivo_txt.write("=" * 70 + "\n")

    print(f"📝 Transcrição salva em: {caminho_saida}")

    resultado_json = {
        "pages": []
    }
    
    for dados in lancamentos_ocr:
        if dados:
            resultado_json["pages"].append(dados)

    for numero_pagina, (mes, bloco) in enumerate(
        competencias.items(),
        start=1
    ):

        pagina_json = converter_payroll_json(
            bloco,
            mes,
            numero_pagina
        )

        resultado_json["pages"].append(pagina_json)

    print(resultado_json)

    return resultado_json


def extrair_com_ocr_especial_doc4(pagina, numero):

    pix = pagina.get_pixmap(dpi=300)

    imagem = Image.open(
        io.BytesIO(pix.tobytes("png"))
    ).convert("RGB")

    bloco = imagem.crop(
        (
            97,
            806,
            2058,
            1972
        )
    )

    # OCR
    texto = pytesseract.image_to_string(
        bloco,
        lang="por"
    )

    competencia = extrair_competencia_ocr(texto)

    lancamentos = extrair_lancamentos_ocr(texto)

    # ==========================================
    # CONVERTER OCR → JSON
    # ==========================================

    if not competencia:
        return None

    mes, ano = competencia.split("/")

    fields = []

    for lancamento in lancamentos:

        fields.append({
            "code": "",
            "label": lancamento["descricao"],
            "reference": "",
            "value": lancamento["valor"]
        })

    resultado_json = {
        "page": numero,
        "year": ano,
        "month": mes,
        "fields": fields,
        "bases": []
    }

    #print("🔥 JSON DOC4:")
    #print(resultado_json)

    return resultado_json
