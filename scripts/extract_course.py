"""Read local course sources without adding copyrighted PDFs to the repo."""
from pathlib import Path
from pypdf import PdfReader

root = Path('/mnt/c/Personal/Fall2026/AI')
for pattern in ('Lec7*', 'Lec9*', 'Lec10*', 'Lec16*', 'Lec17*', 'Lec19*'):
    path = next((root / 'slides_export').glob(pattern + '.pdf'))
    pages = PdfReader(path).pages
    print('\n' + path.name, 'pages:', len(pages))
    for index, page in enumerate(pages):
        text = page.extract_text() or ''
        if any(word in text.lower() for word in ('proximal', 'clipped', 'advantage',
                'markov', 'exploration', 'exploitation', 'backpropagation', 'q-learning')):
            print('PDF page', index + 1, text[:1800].replace('\n', ' '))
path = root / 'AI Final Project proposal.pdf'
print('\nPROPOSAL\n' + '\n'.join(p.extract_text() or '' for p in PdfReader(path).pages))
