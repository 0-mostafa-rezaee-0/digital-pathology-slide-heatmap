# tests

`python3 -m pytest` checks the measurements on drawn nuclei, the field counting, and the sampling on made-up tissue where the right answer is known.

`tests/web` checks the web page: `cd tests/web && npm install && npm test`. It runs the real page in jsdom with a real canvas and checks that JavaScript and Python give the same counts (`golden.json`). It does not check the layout in a browser.
