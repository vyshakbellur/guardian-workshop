"""Check the local demo release's documentation and PPTX content contracts."""
from pathlib import Path
import re
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from demo.simulation import SCENARIOS, simulate

ROOT = Path(__file__).resolve().parent
TEXT = '{http://schemas.openxmlformats.org/drawingml/2006/main}t'


def pptx_text(archive, member):
    return ' '.join(node.text or '' for node in ET.fromstring(archive.read(member)).iter(TEXT))


def require(text, fragment, context):
    if fragment not in ' '.join(text.split()):
        raise ValueError(f'{context}: missing {fragment!r}')


def main():
    guides = [(name, (ROOT / name).read_text()) for name in ('README.md', 'demo/README.md')]
    for name, content in guides:
        require(content, 'python3 demo/transfer_assurance_demo.py', name)
        require(content, 'same process', name)
        require(content, 'not an independent production', name)
        for scenario in SCENARIOS:
            result = simulate(scenario.id)
            balance = f"${result['walletCents'] // 100} / ${result['recipientCents'] // 100}"
            require(content, balance, name)
    decks = sorted((ROOT / 'slides').glob('*.pptx'))
    if len(decks) != 2:
        raise ValueError('Expected both versioned workshop decks')
    for deck in decks:
        with ZipFile(deck) as archive:
            if archive.testzip() is not None:
                raise ValueError(f'{deck.name}: corrupt package')
            members = [n for n in archive.namelist() if re.fullmatch(r'ppt/(slides/slide|notesSlides/notesSlide)\d+\.xml', n)]
            all_text = '\n'.join(pptx_text(archive, name) for name in members)
            for stale in ('/Users/', '[repository-url]', 'file://'):
                if stale in all_text:
                    raise ValueError(f'{deck.name}: nonportable text {stale!r}')
            if deck.name.startswith('SENTINEL'):
                setup = pptx_text(archive, 'ppt/slides/slide4.xml')
                require(setup, 'python3 demo/transfer_assurance_demo.py', deck.name)
                require(setup, 'No packages required', deck.name)
                example = pptx_text(archive, 'ppt/slides/slide7.xml')
                for scenario in SCENARIOS:
                    result = simulate(scenario.id)
                    require(example, scenario.title, deck.name)
                    require(example, f"${result['walletCents'] // 100} / ${result['recipientCents'] // 100}", deck.name)
                for fragment in ('Attempt 7', 'Attempt 13', 'same process', 'not an independent observer', 'Earlier transfers stay spent'):
                    require(example, fragment, deck.name)
                notes = pptx_text(archive, 'ppt/notesSlides/notesSlide7.xml')
                for fragment in ('tick 120', 'not fraud classification', 'not an independent production trust domain'):
                    require(notes, fragment, deck.name)
            else:
                notes = pptx_text(archive, 'ppt/notesSlides/notesSlide11.xml')
                require(notes, 'not included', deck.name)
                require(pptx_text(archive, 'ppt/slides/slide13.xml'), 'python3 demo/transfer_assurance_demo.py', deck.name)
    print('Verified demo outcomes, guides, both PPTX packages, setup, notes and audit caveats.')


if __name__ == '__main__':
    main()
