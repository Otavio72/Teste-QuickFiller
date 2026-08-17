from pypdf import PdfReader
import re
import fitz
import pytesseract
from PIL import Image
import io
import unicodedata
from PIL import Image, ImageEnhance, ImageFilter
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


def extrair_cabecalho(arquivo):
    reader = PdfReader(arquivo)

    texto = ""

    # Por enquanto analisamos apenas a primeira página.
    if reader.pages:
        texto = reader.pages[0].extract_text() or ""

    return texto[:2000]



def identificar_tipo(arquivo):
    cabecalho = extrair_cabecalho(arquivo).upper()
    cabecalho = re.sub(r"\s+", "", cabecalho)

    #print("\n========== CABEÇALHO EXTRAÍDO ==========")
    #print(cabecalho)
    #print("========================================\n")

    for indicador in PAYROLL_INDICADORES_PRINCIPAIS:
        if indicador in cabecalho:
            print(f"✅ Indicador principal encontrado: {indicador}")
            return "PAYROLL"


    for indicador in PAYROLL_INDICADORES_SECUNDARIOS:
        if indicador in cabecalho:
            print(f"✅ Indicador secundário encontrado: {indicador}")
            return "PAYROLL"


    for indicador in TIME_CARD_INDICADORES_PRINCIPAIS:
        if indicador in cabecalho:
            print(f"✅ Indicador TIME-CARD encontrado: {indicador}")
            return "TIME-CARD"

    print("⚠️ Texto insuficiente. Tentando OCR...")

    return extrair_com_ocr(arquivo)




def extrair_com_ocr(arquivo):
    arquivo.seek(0)

    documento = fitz.open(
        stream=arquivo.read(),
        filetype="pdf"
    )

    pagina = documento[0]

    pix = pagina.get_pixmap(dpi=300)

    imagem = Image.open(
        io.BytesIO(pix.tobytes("png"))
    )

    #imagem.save("debug_ocr.png")

    texto = pytesseract.image_to_string(
        imagem,
        lang="por"
    )

    texto = texto.upper()

    texto = unicodedata.normalize("NFD", texto)

    texto = "".join(
        caractere
        for caractere in texto
        if unicodedata.category(caractere) != "Mn"
    )

    texto = re.sub(r"\s+", "", texto)


    #print("\n========== OCR INDENTIFICADO==========")
    #print(texto)
    #print("==========================\n")

    for indicador in PAYROLL_INDICADORES_PRINCIPAIS:
        if indicador in texto:
            return "PAYROLL"

    for indicador in PAYROLL_INDICADORES_SECUNDARIOS:
        if indicador in texto:
            return "PAYROLL"

    for indicador in TIME_CARD_INDICADORES_PRINCIPAIS:
        if indicador in texto:
            return "TIME-CARD"

    for indicador in TIME_CARD_INDICADORES_SECUNDARIOS:
        if indicador in texto:
            return "TIME-CARD"

    return extrair_com_ocr_especial(arquivo)

def extrair_com_ocr_especial(arquivo):
    try:
        arquivo.seek(0)

        documento = fitz.open(
            stream=arquivo.read(),
            filetype="pdf"
        )

        pagina = documento[0]

        pix = pagina.get_pixmap(dpi=300)

        imagem = Image.open(
            io.BytesIO(pix.tobytes("png"))
        ).convert("RGB")

        largura, altura = imagem.size

        corte_superior = imagem.crop(
            (0, 0, largura, altura // 2)
        )

        # Upscale 6x
        corte_superior = corte_superior.resize(
            (
                corte_superior.width * 6,
                corte_superior.height * 6
            ),
            Image.Resampling.LANCZOS
        )

        # Contraste 0.5
        contraste = ImageEnhance.Contrast(corte_superior)

        corte_superior = contraste.enhance(0.5)

        # Nitidez
        corte_superior = corte_superior.filter(
            ImageFilter.SHARPEN
        )

        # Debug
        corte_superior.save("debug_superior_processado.png")

        texto = pytesseract.image_to_string(
            corte_superior,
            lang="por",
            config="--psm 6"
        )

        texto = texto.upper()

        texto = unicodedata.normalize("NFD", texto)

        texto = "".join(
            caractere
            for caractere in texto
            if unicodedata.category(caractere) != "Mn"
        )

        texto = re.sub(r"\s+", "", texto)

        #print("\n========== OCR ESPECIAL ==========")
        #print(texto)
        #print("==================================\n")

        for indicador in TIME_CARD_INDICADORES_PRINCIPAIS:
            if indicador in texto:
                return "TIME-CARD"

        for indicador in TIME_CARD_INDICADORES_SECUNDARIOS:
            if indicador in texto:
                return "TIME-CARD"

        return "DESCONHECIDO"

    finally:
        if os.path.exists("debug_superior_processado.png"):
            os.remove("debug_superior_processado.png")

        if os.path.exists("debug_superior.png"):
            os.remove("debug_superior.png")



    
