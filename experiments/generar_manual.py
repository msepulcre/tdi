"""Genera el manual HTML autocontenido sin dependencias de conversión externas."""
from html import escape
import base64
from pathlib import Path
import re
from tdi.final_project.config import LinkConfig
from tdi.final_project.help_text import FIELD_HELP,UI_HELP

ROOT = Path(__file__).resolve().parents[1]


def inline(text):
    # Primero escapar; los documentos son locales y no admiten HTML arbitrario.
    text = escape(text)
    text = re.sub(r'`([^`]+)`',r'<code>\1</code>',text)
    text = re.sub(r'\*\*([^*]+)\*\*',r'<strong>\1</strong>',text)
    text = re.sub(r'\[([^]]+)\]\((https://[^)]+)\)',r'<a href="\2">\1</a>',text)
    return text


def render_markdown(source):
    """Subconjunto usado por PROYECTO_FINAL.md: títulos, listas, tablas y código."""
    output,paragraph,table = [],[],[]
    listing = None
    code = None
    current_heading = 'Opciones y resultados'
    table_heading = current_heading
    table_count = 0
    figure_count = 0
    def flush():
        if paragraph:
            output.append('<p>'+inline(' '.join(paragraph))+'</p>')
            paragraph.clear()
    def close_list():
        nonlocal listing
        if listing:
            output.append('</'+listing+'>')
            listing = None
    def close_table():
        nonlocal table_count
        if table:
            table_count += 1
            output.append('<div class="table"><table>')
            output.append(f'<caption>Tabla {table_count}. {inline(table_heading)}</caption>')
            for i,row in enumerate(table):
                cell = 'th' if i==0 else 'td'
                output.append('<tr>'+''.join(f'<{cell}>{inline(c)}</{cell}>' for c in row)+'</tr>')
            output.append('</table></div>')
            table.clear()
    for line in source.splitlines()+['']:
        if line.startswith('```'):
            flush(); close_list(); close_table()
            if code is None:
                code = []
            else:
                output.append('<pre><code>'+escape('\n'.join(code))+'</code></pre>')
                code = None
            continue
        if code is not None:
            code.append(line)
            continue
        if line.startswith('|'):
            flush(); close_list()
            if not table:
                table_heading = current_heading
            cells = [c.strip() for c in line.strip('|').split('|')]
            if not all(re.fullmatch(r'[:\- ]+',c) for c in cells):
                table.append(cells)
            continue
        close_table()
        picture = re.fullmatch(r'!\[([^]]*)\]\((docs/[\w./-]+\.(?:svg|png))\)',line)
        if picture:
            flush(); close_list()
            path = (ROOT/picture[2]).resolve()
            if not path.is_relative_to(ROOT/'docs'):
                raise ValueError('Imagen del manual fuera de docs')
            mime = 'image/svg+xml' if path.suffix=='.svg' else 'image/png'
            encoded = base64.b64encode(path.read_bytes()).decode('ascii')
            figure_count += 1
            output.append(f'<figure><img alt="{escape(picture[1])}" style="width:100%;height:auto" src="data:{mime};base64,{encoded}">'
                          f'<figcaption>Figura {figure_count}. {escape(picture[1])}</figcaption></figure>')
            continue
        heading = re.match(r'^(#{1,3}) (.*)',line)
        item = re.match(r'^(?:- |\d+\. )(.*)',line)
        if heading:
            flush(); close_list()
            level,title = len(heading[1]),heading[2]
            current_heading = title
            anchor = 'sec-'+str(len(output))
            output.append(f'<h{level} id="{anchor}">{inline(title)}</h{level}>')
        elif item:
            flush()
            kind = 'ul' if line.startswith('-') else 'ol'
            if listing!=kind:
                close_list(); output.append('<'+kind+'>'); listing=kind
            output.append('<li>'+inline(item[1])+'</li>')
        elif not line.strip():
            flush(); close_list()
        elif listing and line.startswith('  '):
            output[-1] = output[-1][:-5]+' '+inline(line.strip())+'</li>'
        else:
            close_list(); paragraph.append(line.strip())
    return '\n'.join(output)


def generate():
    defaults = LinkConfig().to_dict()
    cards = ''.join(f'<article><h3>{escape(key)}</h3><p>{escape(value)}</p>'
        f'<p class="default">Valor inicial: <code>{escape(str(defaults[key]))}</code></p></article>'
        for key,value in FIELD_HELP.items())
    metrics = ''.join(f'<article><h3>{escape(key)}</h3><p>{escape(value)}</p></article>'
        for key,value in UI_HELP.items())
    body = render_markdown((ROOT/'PROYECTO_FINAL.md').read_text(encoding='utf-8'))
    html = '''<!doctype html><html lang="es"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>TDI · Manual del laboratorio extremo a extremo</title><style>
:root{font:16px/1.6 system-ui,sans-serif;color:#243447;background:#f1f5f8}
body{max-width:1100px;margin:auto;padding:20px}main{background:white;padding:28px;border-radius:12px}
nav{display:flex;gap:18px;flex-wrap:wrap;margin:0 0 18px}a{color:#124e78}h1,h2,h3{line-height:1.25;color:#124e78}
h2{border-top:1px solid #d5e0e8;padding-top:24px}code{background:#edf2f5;padding:2px 4px;overflow-wrap:anywhere}
pre{background:#edf2f5;padding:14px;overflow:auto}pre code{padding:0}table{border-collapse:collapse;width:100%}
th,td{text-align:left;padding:8px;border-bottom:1px solid #ccd7df}.table{overflow:auto}
caption{text-align:left;font-weight:600;padding:8px 0}figcaption{text-align:center;font-size:.9rem;margin-top:8px}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:14px}
article{background:#f5f8fa;border:1px solid #dce5eb;border-radius:8px;padding:14px}article h3{margin:0}
.default{font-size:.85rem;color:#526373}.note{background:#eaf2f8;padding:12px;border-left:4px solid #124e78}
@media print{body{padding:0;background:white}main{padding:0}article{break-inside:avoid}nav{display:none}}
</style><main><nav><a href="#inicio">Funcionamiento</a><a href="#parametros">Parámetros y ?</a>
<a href="#panel">Campos del panel y métricas</a></nav><div id="inicio"></div>
<p class="note">Manual autocontenido · TDI 2026–2027. En el panel, cada signo <b>?</b> muestra una explicación local.
Este documento amplía esas ayudas y se puede guardar o imprimir sin conexión. Los valores iniciales sirven para explorar.</p>'''
    html += body+'<h2 id="parametros">Referencia de todos los parámetros</h2><div class="cards">'+cards+'</div>'
    html += '<h2 id="panel">Campos del panel y métricas</h2><div class="cards">'+metrics+'</div></main>'
    # En about:srcdoc, un enlace # puede resolverse contra la URL del panel.
    # Mantener la navegación dentro del propio documento, también sin servidor.
    html += '''<script>document.addEventListener('click',function(event){
const link=event.target.closest('a[href^="#"]');if(!link)return;
const target=document.getElementById(link.getAttribute('href').slice(1));
if(target){event.preventDefault();target.scrollIntoView({block:'start'});}
});</script></html>\n'''
    target = ROOT/'docs/manual_proyecto_final.html'
    target.parent.mkdir(exist_ok=True)
    target.write_text(html,encoding='utf-8')
    return target


if __name__=='__main__':
    print(generate())
