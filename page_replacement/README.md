# Page Replacement Algorithms Simulator
Operating Systems course project — Python 3 with a Tkinter GUI.

## Files
| File | Purpose |
|---|---|
| `app.py` | Graphical user interface (the file you run) |
| `algorithms.py` | The five algorithms: FIFO, LRU, OPT, LFU, Second Chance |
| `run.bat` | Double-click launcher for Windows |

## Running from scratch (Windows)
1. Download Python 3.10 or newer from python.org.
2. During installation tick **Add python.exe to PATH**, then click Install Now.
3. Check the installation: open CMD and type `python --version`.
4. Unzip the project folder, e.g. to `C:\PageReplacement`.
5. Start the program in either way:
   - double-click `run.bat`, or
   - from CMD:
     ```
     cd C:\PageReplacement
     python app.py
     ```

No extra libraries are needed; tkinter ships with Python.

## Testing the algorithms without the GUI
```
python algorithms.py
```
Expected result for the default string 7 0 1 2 0 3 0 4 2 3 0 3 2 1 2 0 1 7 0 1 with 3 frames:
FIFO = 15, LRU = 12, OPT = 9, LFU = 13, Second Chance = 14 faults.

## How to use
- Type the reference string separated by spaces or commas, or press **Random string**.
- Choose the number of frames (1–10) and the algorithm.
- **Run**: shows the whole table.
- **Next step**: executes one reference.
- **Auto play**: animates the simulation step by step.
- **Reset**: clears the table.
- **Compare Algorithms** tab: runs all five on the same input and draws a bar chart of page faults.

## Customising
Edit the settings at the top of `app.py`: `APP_TITLE`, `COURSE`, `AUTHOR` (your name in the header),
`DEFAULT_REFS`, `MAX_FRAMES`, `MAX_REFS`, `PLAY_DELAY`.
