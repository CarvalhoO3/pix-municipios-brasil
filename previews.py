"""
Imagens de divulgação do painel, feitas a partir de prints reais dele.

1. Serve a pasta do projeto num servidor local e abre o painel.html no
   Chromium (Playwright): um print do topo no computador (1440 px) e um print
   da busca "Sua cidade" no celular (390 px).
2. Monta as peças em previews/composicao.html (os números vêm de
   resultados/numeros.json) e salva:
   - linkedin-imagem.png  1080 x 1350, para anexar ao post (fora do git)
   - og.png               1200 x 630, a prévia do link (og:image do painel)
   - graficos/capa-readme.png  a imagem do topo do README

Como rodar (depois do analise.py):  python -I previews.py
Precisa do Playwright com o Chromium: pip install playwright && playwright install chromium
"""
import functools
import http.server
import sys
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.stdout.reconfigure(encoding="utf-8")

PASTA = Path(__file__).resolve().parent
PREVIEWS = PASTA / "previews"


def servidor():
    class Silencioso(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass
    manipulador = functools.partial(Silencioso, directory=str(PASTA))
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), manipulador)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"


def prints_do_painel(navegador, base):
    # computador: o topo, com o número de Campinas e o mapa já desenhados
    pg = navegador.new_page(viewport={"width": 1440, "height": 820}, device_scale_factor=2)
    pg.emulate_media(reduced_motion="reduce")  # o print pega o estado final, sem animação no meio
    pg.goto(f"{base}/painel.html", wait_until="networkidle")
    pg.evaluate("document.fonts.ready")
    pg.screenshot(path=str(PREVIEWS / "print-desktop.png"))
    pg.close()
    # celular: a busca "Sua cidade" com o resultado de Campinas
    pg = navegador.new_page(viewport={"width": 390, "height": 760}, device_scale_factor=2,
                            is_mobile=True, has_touch=True)
    pg.emulate_media(reduced_motion="reduce")
    pg.goto(f"{base}/painel.html", wait_until="networkidle")
    pg.evaluate("document.fonts.ready")
    pg.evaluate("""() => {
        const alvo = document.querySelector('#sua-cidade .painel');
        window.scrollTo(0, alvo.getBoundingClientRect().top + window.scrollY - 64);
    }""")
    pg.wait_for_timeout(300)
    pg.screenshot(path=str(PREVIEWS / "print-celular.png"))
    pg.close()


def compor(navegador, base, modo, largura, altura, destino, escala=1):
    pg = navegador.new_page(viewport={"width": largura, "height": altura}, device_scale_factor=escala)
    pg.goto(f"{base}/previews/composicao.html?modo={modo}", wait_until="networkidle")
    pg.wait_for_selector("body[data-pronto='1']")
    pg.locator("#peca").screenshot(path=str(destino))
    pg.close()
    print(f"{destino.relative_to(PASTA)}: {largura * escala} x {altura * escala}")


if __name__ == "__main__":
    srv, base = servidor()
    with sync_playwright() as p:
        navegador = p.chromium.launch()
        prints_do_painel(navegador, base)
        compor(navegador, base, "post", 1080, 1350, PASTA / "linkedin-imagem.png")
        compor(navegador, base, "og", 1200, 630, PASTA / "og.png")
        compor(navegador, base, "og", 1200, 630, PASTA / "graficos" / "capa-readme.png", escala=2)
        navegador.close()
    srv.shutdown()
