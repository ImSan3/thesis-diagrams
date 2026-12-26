"""Render editable draw.io pages to numbered PNGs, in document order."""
import os,sys,shutil,subprocess,tempfile
from pathlib import Path
import fitz
from lxml import etree as E
src,out=map(Path,sys.argv[1:])
pages=E.parse(str(src)).findall('diagram')
if not pages: raise ValueError('Expected a multipage mxfile')
exe=os.environ.get('DRAWIO') or shutil.which('drawio') or shutil.which('draw.io') or '/Applications/draw.io.app/Contents/MacOS/draw.io'
out.mkdir(exist_ok=True,parents=True)
with tempfile.TemporaryDirectory() as d:
    pdf=Path(d)/'render.pdf'
    subprocess.run([exe,'-x','-f','pdf','-a','--crop','-o',str(pdf),str(src.resolve())],check=True,timeout=180)
    doc=fitz.open(pdf)
    if len(doc)!=len(pages): raise ValueError('Page count mismatch')
    for i,p in enumerate(doc):
        tmp=fitz.open()
        target=tmp.new_page(width=p.rect.width+12,height=p.rect.height+12)
        target.show_pdf_page(p.rect+(6,6,6,6),doc,i)
        name=out/f'{i+1:02}.png'
        target.get_pixmap(matrix=fitz.Matrix(4,4)).save(str(name))
        target.get_pixmap().save(str(out/f'preview-{i+1:02}.png'))
        print(name,pages[i].get('name'))
