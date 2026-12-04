# Run Signal Snap in VS Code

1. File > Open Folder... and choose this `signal-snap` folder.
2. Open the terminal: Terminal > New Terminal.
3. Create a virtual environment and install Flask.

   Mac / Linux:
       python3 -m venv .venv
       source .venv/bin/activate
       pip install -r requirements.txt

   Windows (PowerShell):
       py -m venv .venv
       .venv\Scripts\Activate.ps1
       pip install -r requirements.txt
   (If PowerShell blocks activation, run once:
    Set-ExecutionPolicy -Scope CurrentUser RemoteSigned)

4. Optional, run the tests:   python test_simulate.py
5. Start the app:             flask run
6. Open http://127.0.0.1:5000 in your browser (Ctrl/Cmd+click the link in the terminal).
7. Stop the server with Ctrl+C.

Needs internet (Blockly loads from unpkg.com).
All files are included, including static/blocks.js, stage.js and guide.js.
