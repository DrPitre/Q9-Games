# Kalah and Pigeon Plague

Run `kalah` and enter `k` for Kalah or `p` for Pigeon Plague (Dead-Pan).
Choose depth 2 for a quick game and 1 to move first. Enter a bin number
from 1 through 6. In Kalah collect as many stones as possible in your
store. In Pigeon Plague try to empty your bins first.

The build reads M. J. Knudsen's portable C sources from the pinned
NitrOS-9 Games revision using NITROS9_GAMES_ROOT or the upstream repository.
The generated engine stays in the build directory. The adapter handles
line input, Q9 console output and signed character arithmetic.

Run `python3 tests/kalah.py` from Q9-Games for the host tests.
