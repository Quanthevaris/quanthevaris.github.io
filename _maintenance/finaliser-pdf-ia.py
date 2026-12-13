"""Ajoute la licence MIT au PDF exporté et conserve deux copies identiques."""
from io import BytesIO
from pathlib import Path
from pypdf import PdfReader, PdfWriter

ROOT = Path(__file__).resolve().parents[1]
pdf = ROOT / 'guide-assistant-ia.pdf'
reader = PdfReader(BytesIO(pdf.read_bytes()))
writer = PdfWriter(clone_from=reader)
# Chromium ajoute logiciel, dates de modification et XMP : on ne les publie pas.
CLES_RETIREES = {'/Producer', '/Creator', '/ModDate', '/Trapped'}
writer.metadata = {k: v for k, v in (reader.metadata or {}).items() if k not in CLES_RETIREES}
if '/Metadata' in writer._root_object:
    del writer._root_object['/Metadata']
licence = (ROOT / 'assets/pdf/LICENCE-MIT.txt').read_bytes()
if 'LICENCE-MIT.txt' in reader.attachments:
    if reader.attachments['LICENCE-MIT.txt'] != [licence]:
        raise ValueError('Licence jointe différente : refaire l’export HTML vers PDF.')
else:
    writer.add_attachment('LICENCE-MIT.txt', licence)
sortie = BytesIO()
writer.write(sortie)
for chemin in (pdf, ROOT / 'assets/pdf/assistant-ia-guide.pdf'):
    chemin.write_bytes(sortie.getvalue())
print('Licence MIT jointe aux deux copies PDF identiques.')
