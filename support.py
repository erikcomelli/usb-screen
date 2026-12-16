"""
Botao "Apoiar" (doacao voluntaria): Ko-fi pra qualquer pais e Pix pra quem usa o app em portugues.
O app continua 100% gratis; nada aparece sozinho, so quando a pessoa clica em "Apoiar".

O Pix "copia e cola" (BR Code estatico, sem valor) e o QR sao gerados aqui mesmo a partir da chave,
sem depender de servico de fora.
"""
import io
import re

KOFI_URL = "https://ko-fi.com/erikcomelli"
PIX_KEY = "541c16c5-470b-4060-88e5-1e759eb525a6"  # chave aleatoria
PIX_NAME, PIX_CITY = "ERIK", "BRASIL"  # vao dentro do codigo; o banco mostra o nome cadastrado de verdade

ENABLED = True


def _f(tag: str, value: str) -> str:
    return f"{tag}{len(value):02d}{value}"


def _crc16(s: str) -> str:
    """CRC16-CCITT (polinomio 0x1021, inicio 0xFFFF), o que o BR Code usa no campo 63."""
    c = 0xFFFF
    for b in s.encode("utf-8"):
        c ^= b << 8
        for _ in range(8):
            c = ((c << 1) ^ 0x1021) if c & 0x8000 else c << 1
            c &= 0xFFFF
    return f"{c:04X}"


def pix_code(key: str = PIX_KEY, name: str = PIX_NAME, city: str = PIX_CITY) -> str:
    """Pix copia e cola estatico, sem valor (quem paga escolhe)."""
    p = (_f("00", "01") + _f("26", _f("00", "br.gov.bcb.pix") + _f("01", key)) + _f("52", "0000")
         + _f("53", "986") + _f("58", "BR") + _f("59", name[:25]) + _f("60", city[:15])
         + _f("62", _f("05", "***")) + "6304")
    return p + _crc16(p)


def qr_svg(text: str, size: int = 176) -> str:
    """QR em SVG (vetor, nitido em qualquer zoom)."""
    import qrcode
    import qrcode.image.svg
    img = qrcode.make(text, image_factory=qrcode.image.svg.SvgPathImage, box_size=10, border=2)
    buf = io.BytesIO()
    img.save(buf)
    svg = re.sub(r"<\?xml[^>]*\?>", "", buf.getvalue().decode("utf-8"))
    return re.sub(r'width="[^"]*" height="[^"]*"', f'width="{size}" height="{size}"', svg, count=1)


def info() -> dict:
    code = pix_code()
    return {"kofi": KOFI_URL, "pix_key": PIX_KEY, "pix_code": code, "pix_qr": qr_svg(code)}


if __name__ == "__main__":
    assert _crc16("123456789") == "29B1"
    print(pix_code())
