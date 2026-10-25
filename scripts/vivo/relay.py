"""Arranca el relay local de solo lectura del feed IEX (ver `src/eslabon/vivo/relay.py`).

Uso:  .venv\\Scripts\\python.exe scripts\\vivo\\relay.py            # IEX en vivo (30 por stream + resto por REST)
      .venv\\Scripts\\python.exe scripts\\vivo\\relay.py --prueba   # stream de prueba v2/test (FAKEPACA), 24/7
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from eslabon.vivo.relay import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
