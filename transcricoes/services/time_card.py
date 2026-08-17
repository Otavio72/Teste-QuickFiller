import fitz
import io
from PIL import Image
import pytesseract
import re
from datetime import datetime

TIME_CARD_INDICADORES_PRINCIPAIS = [
    "FOLHADEFREQUENCIA",
    "PONTOELETRONICO",
    "CARTAODEPONTO",
]

TIME_CARD_INDICADORES_SECUNDARIOS = [
    "SIPON",
    "POEL,C-CONSULTAPONTOELETRONICO",
    "ENTRADA-SAIDA",
    "QUINZENA",
    "MANHA",
    "TARDE",
]

resultado_json = {
                "pages": []
            }

competencias = {}

def converter_time_card_json(bloco, mes):

    print("\n" + "=" * 70)
    print("🧪 BLOCO RECEBIDO PELO PARSER")
    print("=" * 70)
    print(bloco)
    print("=" * 70)

    dias = []

    linhas = bloco.splitlines()

    dia_atual = None
    horarios_atual = []

    def salvar_dia():

        if dia_atual is None:
            return

        dia, horarios = dia_atual, horarios_atual

        punches = []

        for indice, horario in enumerate(horarios):

            kind = "IN" if indice % 2 == 0 else "OUT"

            punches.append({
                "kind": kind,
                "time_raw": horario,
                "time_hhmm": horario
            })

        mes_numero, ano = mes.split("/")

        date_raw = (
            f"{int(dia):02d}/"
            f"{mes_numero}/"
            f"{ano}"
        )

        dias.append({
            "date_raw": date_raw,
            "punches": punches
        })


    for linha in linhas:

        linha = linha.strip()

        match = re.match(
            r"^(\d{1,2})\s*-?\s*"
            r"(DOM|SEG|TER|QUA|QUI|SEX|SAB|FER)\b",
            linha,
            re.IGNORECASE
        )

        if match:

            # salva o dia anterior
            salvar_dia()

            dia_atual = match.group(1)

            horarios_atual = []

            # pega todos os horários da linha
            horarios = re.findall(
                r"\b\d{2}:\d{2}\b",
                linha
            )

            # remove o horário da jornada
            if horarios:
                horarios = horarios[1:]

            horarios_atual.extend(horarios)

        else:

            # linha continuada do mesmo dia
            horarios = re.findall(
                r"\b\d{2}:\d{2}\b",
                linha
            )

            horarios_atual.extend(horarios)


    # salva o último dia
    salvar_dia()

    return dias

def organizar_competencias(texto_completo):

    padrao_data = re.compile(
        r"(?m)^\s*\d{1,2}\s*/\s*\d{1,2}\s*/\s*\d{4}\s+"
    )

    datas = list(padrao_data.finditer(texto_completo))

    if not datas:
        return {}

    

    for indice, data in enumerate(datas):

        data_str = re.search(
            r"\d{1,2}\s*/\s*\d{1,2}\s*/\s*\d{4}",
            data.group()
        ).group()

        data_str = re.sub(r"\s+", "", data_str)

        try:

            data_obj = datetime.strptime(
                data_str,
                "%d/%m/%Y"
            )

        except ValueError:

            print(
                f"⚠️ Data ignorada pelo OCR: {data_str}"
            )

            continue
    
        mes = data_obj.strftime("%m/%Y")

        inicio = data.start()

        if indice + 1 < len(datas):
            fim = datas[indice + 1].start()
        else:
            fim = len(texto_completo)

        bloco = texto_completo[inicio:fim]

        if mes not in competencias:
            competencias[mes] = ""

        competencias[mes] += bloco

    return competencias

def extrair_com_ocr_especial(pagina,numero):
    pix = pagina.get_pixmap(dpi=300)

    imagem = Image.open(
        io.BytesIO(pix.tobytes("png"))
    ).convert("RGB")

    largura, altura = imagem.size

    # Corta o cabeçalho
    imagem_dados = imagem.crop(
        (
            0,
            int(altura * 0.10),
            largura,
            altura
        )
    )

    caminho_debug = f"time_card_3_pagina_{numero}.png"

    imagem_dados.save(caminho_debug)

    print(
        f"🖼️ OCR especial salvo em: "
        f"{caminho_debug}"
    )

    texto = pytesseract.image_to_string(
        imagem_dados,
        lang="por"
    )

    #print(texto)
    return texto

def extrair_time_card(arquivo):
    arquivo.seek(0)

    documento = fitz.open(
        stream=arquivo.read(),
        filetype="pdf"
    )

    caminho_saida = "time_card_debug.txt"

    texto_completo = ""

    with open(caminho_saida, "w", encoding="utf-8") as arquivo_txt:

        arquivo_txt.write("=" * 70 + "\n")
        arquivo_txt.write("📄 TRANSCRIÇÃO TIME-CARD\n")
        arquivo_txt.write("=" * 70 + "\n")
        arquivo_txt.write(
            f"📑 Total de páginas: {len(documento)}\n"
        )

        for numero, pagina in enumerate(documento, start=1):

            texto = pagina.get_text()

            texto_normalizado = texto.upper()

            texto_normalizado = re.sub(
                r"\s+",
                "",
                texto_normalizado
            )

            possui_indicador = False

            for indicador in TIME_CARD_INDICADORES_PRINCIPAIS:
                if indicador in texto_normalizado:
                    possui_indicador = True
                    break

            if not possui_indicador:

                for indicador in TIME_CARD_INDICADORES_SECUNDARIOS:
                    if indicador in texto_normalizado:
                        possui_indicador = True
                        break

            if not possui_indicador:

                print(
                    f"⚠️ Página {numero} sem indicadores "
                    "de Time Card. Tentando OCR..."
                )

                texto = extrair_com_ocr(pagina)

            texto_completo += texto + "\n"

        texto_normalizado = texto_completo.upper()

        padrao_mes = re.compile(
    r"(?i)(?:MÊS|MES)\s*/\s*ANO\s*:\s*"
    r"(\d{1,2})\s*/\s*(\d{4})"
)
        
        competencias_encontradas = list(
            padrao_mes.finditer(texto_completo)
        )


        #competencias = {}

        if not competencias_encontradas:

            print(
                "⚠️ Nenhuma competência encontrada pelo formato normal."
                )

            texto_especial_completo = ""

            for numero, pagina in enumerate(documento, start=1):

                texto_especial = extrair_com_ocr_especial(
                    pagina,
                    numero
                )

                texto_especial_completo += texto_especial + "\n"

            competencias = organizar_competencias(
                texto_especial_completo
            )

        else:

            competencias = {}

        for indice, competencia in enumerate(competencias_encontradas):

            #mes = competencia.group(1).upper()

            #mes = corrigir_competencia(
             #   competencia.group(1)
              #  if competencia.lastindex
               # else competencia.group(0)
            #)

            mes = competencia.group(1)

            ano = competencia.group(2)

            mes = f"{int(mes):02d}/{ano}"

            inicio = competencia.end()

            if indice + 1 < len(competencias_encontradas):
                fim = competencias_encontradas[indice + 1].start()
            else:
                fim = len(texto_completo)

            bloco = texto_completo[inicio:fim]

            if mes not in competencias:
                competencias[mes] = ""

            competencias[mes] += "\n" + bloco



            resultado_json = {
                    "pages": []
                }

            for numero_pagina, (mes, bloco) in enumerate(
                    competencias.items(),
                    start=1
                ):

                    dias = converter_time_card_json(
                        bloco,
                        mes
                    )

                    resultado_json["pages"].append({
                        "page": numero_pagina,
                        "days": dias
                    })

            print("🔥 JSON FINAL TIME CARD:")
            print(resultado_json)

            return resultado_json

def extrair_com_ocr(pagina):

    pix = pagina.get_pixmap(dpi=300)

    imagem = Image.open(
        io.BytesIO(pix.tobytes("png"))
    ).convert("RGB")

    texto = pytesseract.image_to_string(
        imagem,
        lang="por"
    )

    return texto