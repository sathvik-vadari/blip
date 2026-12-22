# The board runs this when it starts. The program is in ticker.py, which setup_board.py compiles
# first: compiling on the board would leave too little memory for secure connections.
import ticker

ticker.start()
