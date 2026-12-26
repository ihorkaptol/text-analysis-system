# Text Analysis System

A desktop application that recognises printed text in images (screenshots, photos of pages) and analyses it, processing many images in parallel on several CPU cores.

Built as a coursework project for the "Computer Systems" course at Kharkiv National University of Radio Electronics (NURE). Besides the application itself, the project measures how processing speed scales with the number of processes and compares the results with an M/M/N queueing model and Amdahl's law.

![Processing tab](docs/processing.png)
![Experiment tab](docs/experiment.png)

## Features

- **Text recognition** with Tesseract OCR (Ukrainian + English)
- **Text analysis**: word and sentence counts, unique words, average word length, most frequent words, language detection
- **Parallel processing** of images on N worker processes with a shared FIFO queue
- **Processing tab**: choose images, set the number of processes, see results as they arrive, search in the recognised text with highlighting, preview and zoom the image, save a result as TXT or JSON
- **Experiment tab**: run a series on 1-20 processes, live table and speedup chart (measured, ideal and Amdahl's law), hover a point or click a row to see its values, export to CSV
- Light and dark theme (Sun Valley)

## Requirements

- Windows 10/11 (the dataset generator uses fonts from `C:\Windows\Fonts`)
- Python 3.15 (developed and tested on this version)
- [Tesseract OCR 5](https://github.com/UB-Mannheim/tesseract/wiki) with the `ukr` and `eng` language data, added to `PATH`

## Installation

```
git clone https://github.com/ihorkaptol/text-analysis-system.git
cd text-analysis-system
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
tesseract --version
```

The last command should print the Tesseract version. If it is not found, add the Tesseract folder (for example `C:\Program Files\Tesseract-OCR`) to `PATH`.

## Usage

Run the application:

```
python main.py
```

Generate the dataset for the Experiment tab (48 images, fixed seed):

```
python -m scripts.generate_dataset
```

Other scripts are run from the project root as modules:

| Command | What it does |
|---|---|
| `python -m scripts.run_sequential` | processes sample images on one process, measures T1 and service time |
| `python -m scripts.run_experiments` | full experiment on 1-20 processes, saves `results/experiments.csv` |
| `python -m scripts.compare_preprocessing` | compares preprocessing variants (grayscale, Otsu, upscale, median) |
| `python -m scripts.mm_n_report` | M/M/N queueing model calculations for the measured service rate |
| `python -m scripts.amdahl` | serial fraction by Amdahl's law, saves `results/speedup_amdahl.png` |

Run the tests:

```
pytest
```

## Project structure

```
main.py                 application entry point
textsys/                library
    ocr.py              Tesseract wrapper, confidence
    preprocessing.py    grayscale, autocontrast, upscale, median, Otsu
    text_analysis.py    TextAnalyzer and TextStats
    pipeline.py         one request: preprocess, OCR, analyse, timing
    worker.py           parallel processing with ProcessPoolExecutor
    experiment.py       dataset loading and timing of one run
    queueing.py         M/M/N formulas
    paths.py            all project paths in one place
    gui/                Tkinter interface (app, image viewer, theme colours)
scripts/                experiments and reports
tests/                  pytest tests
assets/                 application icon
data/samples/           sample images
```

## How it works

Each image is a request. Serving a request has three stages, and its service time is

```
theta = t_pre + t_ocr + t_an
```

OCR takes about 98% of that time, so it is the part that is parallelised. Requests wait in one FIFO queue and a free worker process takes the next one. Each worker runs Tesseract in a single thread (`OMP_THREAD_LIMIT=1`), so one process uses one logical CPU. The GUI runs the work in a background thread and receives results through a queue, so the window never freezes.

## Results

48 images, mean of 3 runs, Intel Core i5-14600KF (6 P-cores with Hyper-Threading + 8 E-cores, 20 logical processors):

| N | T, s | Speedup S | Efficiency E |
|---|---|---|---|
| 1 | 10.84 | 1.00 | 1.00 |
| 2 | 5.65 | 1.92 | 0.96 |
| 4 | 3.09 | 3.51 | 0.88 |
| 8 | 2.28 | 4.75 | 0.59 |
| 12 | 2.12 | 5.11 | 0.43 |
| 16 | 2.21 | 4.90 | 0.31 |
| 20 | 2.38 | 4.55 | 0.23 |

- Up to 4 processes the speedup is close to ideal.
- The highest speedup is at 12 processes, when all threads of the P-cores are busy. After that new processes land on the slower E-cores and the speedup drops.
- The serial fraction estimated by Amdahl's law grows from 0.04 to 0.18 with N, which shows that overheads (process start-up, shared cores, cache and memory) grow with the number of processes.
- For the fastest response 4 processes are optimal, for the highest throughput 12.

Repeated runs differ by up to about 15% depending on background load (other programs, power mode), so the screenshot above shows a slightly different run. The table is the series used in the coursework.

## Limitations

- Tesseract works best on flat, evenly lit scans. On photos with shadows, curved pages or perspective, recognition errors are visible.
- With `ukr+eng` together, similar Latin and Cyrillic letters can be confused (for example `.NET` read as `мет`).
- Confidence can be high even when some characters are wrong.

## Tech stack

Python, Tesseract OCR (pytesseract), Pillow, OpenCV, NumPy, langdetect, Tkinter with sv-ttk, matplotlib, pytest
