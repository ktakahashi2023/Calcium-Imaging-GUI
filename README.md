# ARC-INTREPID Imaging – Calcium Imaging GUI

Desktop application (PyQt6) for the analysis of widefield calcium-imaging recordings acquired with alternating
blue/violet illumination. It covers two experiments:

- **Gabor mapping**: trial-averaged ΔF/F response to a localised stimulus and a mask of the responsive cortex.
- **Retinotopic mapping**: magnitude and phase maps for four bar-sweep directions and the visual field sign map.

Both pipelines open an interactive viewer and a **Mask Curator**, where the region of interest is drawn and saved.
**Prepare Mask** then combines a Gabor mask with a retinotopic mask.

For any questions, open an issue on GitHub.

## Contents

1. [Installation](#installation)
2. [Data organisation](#data-organisation)
3. [Experiment parameters](#experiment-parameters)
4. [Using the GUI](#using-the-gui)
   - [Main window](#main-window)
   - [Gabor mapping analysis](#gabor-mapping-analysis)
   - [Viewer](#viewer)
   - [Mask Curator](#mask-curator)
   - [Intensity analysis](#intensity-analysis)
   - [Retinotopic mapping](#retinotopic-mapping)
   - [Prepare Mask](#prepare-mask)
5. [Output files](#output-files)
6. [Critical aspects](#critical-aspects)
7. [License and third-party code](#license-and-third-party-code)

## Installation

Requirements:

- Windows 10/11: the GUI uses Windows-only calls to open files and folders.
- Python 3.11 or 3.12.
- The packages listed in `requirements.txt`. Among them, [wfield](https://github.com/jcouto/wfield) is used to read
  the analog files; it also installs PyQt5, which the GUI does not use.

```powershell
git clone https://github.com/ktakahashi2023/Calcium-Imaging-GUI.git
cd Calcium-Imaging-GUI
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Start the GUI from the repository folder:

```powershell
python gui.py
```

## Data organisation

### Recording folder (Gabor and retinotopy)

One folder per recording, as written by the acquisition software (WidefieldImager format):

```
12-Nov-2025_1/
├── frameTimes_0001.mat     trial 1: frame times and metadata (imgSize, preStim, postStim)
├── <name>_0001.tif         trial 1: image stack, blue and violet frames interleaved
├── Analog_1.dat            trial 1: analog channels
├── frameTimes_0002.mat
├── ...
└── save_directory/         created by the GUI: every output is written here
```

- The three files of a trial must carry the same trial number after the last underscore (`frameTimes_0003.mat`,
  `<name>_0003.tif`, `Analog_3.dat`).
- The `.mat` and `.tif` files are paired in alphabetical order and the analog files in numerical order. The trial
  numbers in the `.mat` and `.tif` names must therefore be zero-padded (`0001`, `0002`, …).
- `preStim` and `postStim` (frames before and after stimulus onset) are read from the `frameTimes` files.
  *Baseline duration* in the folder dialog shows `preStim`. The ΔF/F baseline is the period before the stimulus
  onset detected on the stimulus line.
- Every trial must end with dark frames (illumination off). They are used to find the last valid frame. A trial
  in which they are not found is dropped from the analysis (see [Critical aspects](#critical-aspects)).
- Analog channels are addressed by their 0-based index in `Analog_*.dat` (see
  [Experiment parameters](#experiment-parameters)). Channel 0 and the last channel cannot be used as stimulus or
  LED lines.

### Stimulus (TTL) folder, retinotopy only

Written by the stimulus presentation software:

```
ttl_output/
├── flip_info.csv                  stimulus log: trial_start, direction, phase (baseline, sweep, …), datetime
├── texture_info_left2right.csv    bar position per stimulus frame, one file per direction
├── texture_info_right2left.csv
├── texture_info_top2bottom.csv
├── texture_info_bottom2top.csv
└── <settings>.pkl                 stimulus settings
```

The `.pkl` file is loaded with Python's `pickle`, which can execute code: only open folders produced by your own
stimulus software.

## Experiment parameters

Factory values are stored in `gui/defaults/gabor_mapping_factory.yaml` and
`gui/defaults/retinotopy_mapping_factory.yaml`.

- **Defaults → Gabor Analyses** or **Defaults → Retinotopic Mapping** opens the parameter editor. **Confirm** saves the
  values to `gui/defaults/gabor_mapping_custom.yaml` or `retinotopy_mapping_custom.yaml`; from then on that file
  replaces the factory file for every analysis. **Reset Default** puts the factory values back in the editor; press
  **Confirm** to save them.
- **MODIFY PARAMS**, in the folder-selection dialog, changes the values for the current analysis only.

| Parameter (YAML key) | Gabor | Retinotopy | Meaning |
|---|---|---|---|
| Camera sampling rate (`CAMERA_SAMPLING_RATE`) | 30 | 30 | Camera frame rate (Hz) |
| Analog sampling rate (`ANALOG_SAMPLING_RATE`) | 1000 | 1000 | Sampling rate of `Analog_*.dat` (Hz) |
| Stimulus line (`STIMULUS_LINE`) | 1 | 1 | Analog channel carrying the stimulus signal |
| Blue line (`BLUE_LINE`) | 2 | 2 | Analog channel carrying the blue LED trigger |
| Violet line (`VIOLET_LINE`) | 3 | 3 | Analog channel carrying the violet LED trigger |
| Kernel smoothing factor (`KERNEL_SMOOTHING_FACTOR`) | 5 | 5 | Width (frames) of the moving average applied to the violet signal before the hemodynamic regression |
| Colormap min / max (`COLORMAP_RANGE_MIN`, `COLORMAP_RANGE_MAX`) | 0 / 40 | 110 / 120 | Default colormap range, in ΔF/F × 10⁴ |
| `STIMULUS_*` | – | see YAML | Monitor geometry and bar parameters, used only to re-create the stimulus movie shown next to the response |

## Using the GUI

The screenshots below were taken with a synthetic recording.

### Main window

![Main window](docs/images/main_window.png)

| Button | Action |
|---|---|
| NEW GABOR ANALYSES | Analyse a Gabor-mapping recording |
| RETINOTOPIC MAPPING | Analyse a retinotopic-mapping recording |
| OPEN OLD GABOR ANALYSES | Re-open an analysed Gabor recording without re-running the analysis |
| OPEN OLD RETINOTOPIC MAPPING | Re-open an analysed retinotopic recording |
| PREPARE MASK | Combine a Gabor mask with a retinotopic mask |

Menu bar: **Files → Back to Main / Close Program**, and **Defaults** (parameter editor).

To re-open an analysis, select the recording folder or its `save_directory`. It must contain
`stack_time_aligned.npy`, `stack_time_aligned.avi` and `stimon_info.npy`. Retinotopic recordings also need
`retinotopic_stimulus.avi` and `sign_map.jpg`.

### Gabor mapping analysis

<img src="docs/images/select_folder_gabor.png" width="600" alt="Folder selection">

1. **NEW GABOR ANALYSES** opens *Select Folder for analysis*.
2. **SELECT CALCIUM IMAGING FOLDER**: choose the recording folder. The dialog reports the number of recordings, the
   validity status, the image size and the baseline duration (`preStim`, in frames). Check them before continuing.
3. Optional steps:
   - **MODIFY PARAMS** changes the parameters for this analysis only.
   - **FRAGMENTED** analyses the recording in blocks of trials (see below).
4. **START ANALYSES** starts the analysis. A progress dialog appears, and **STOP** cancels the analysis.

<img src="docs/images/progress_dialog.png" width="420" alt="Progress dialog">

The viewer opens when the analysis ends.

**Fragmented analysis.** The slider sets the number of consecutive trials per fragment (minimum 10). Each fragment is
averaged separately, and the fragment averages are played one after the other, so that changes of the response
across the session can be followed. The contours drawn on each fragment are kept for the Mask Curator's
**Draw History**.

<img src="docs/images/fragmented_dialog.png" width="200" alt="Fragmented dialog">

### Viewer

![Gabor viewer](docs/images/gabor_visualization.png)

- **Averaged Stack** (left): trial-averaged ΔF/F movie.
- **Temptative Mask** (right): automatic (watershed) segmentation of the responsive region, as a starting point for
  the mask.
- **Playback Controls** (bottom), from left to right:
  - Labels: frame number, image size (width × height) and recording folder.
  - Epoch bar for the current frame: green *Baseline*, red *Stimulus On*, yellow *Post-stimulus*.
  - Buttons: play/pause, **SELECT FRAME** (opens the Mask Curator), **INTENSITY ANALYSIS**.
  - Time and slider.
- Movies play at 0.3× real time.

**Colormaps.** Choose a colormap in **Visualization Utils** (top). A dialog asks for the display range:

<img src="docs/images/colormap_dialog.png" width="212" alt="Colormap range">

Min and max are in ΔF/F × 10⁴ (40 = 0.4 % ΔF/F). Values outside the range are clipped. The colormap movie is saved
in `save_directory` and opens in a separate, always-on-top window. That window follows the main slider and the
play button. The scale bar in its top-left corner runs from 0 (min) to 1 (max).

![Colormap player](docs/images/colormap_player.png)

### Mask Curator

Pause on the frame where the response is clearest, then press **SELECT FRAME**. The Mask Curator opens that frame of
the colormap movie. If no colormap was chosen, it uses Parula with the default range.

<table>
<tr>
<td><img src="docs/images/mask_curator_contour.png" alt="Contour"></td>
<td><img src="docs/images/mask_curator_generated_gabor.png" alt="Generated mask"></td>
</tr>
<tr>
<td align="center">Contour drawn around the response</td>
<td align="center">After GENERATE MASK (1)</td>
</tr>
</table>

1. Draw **one closed contour** around the region, holding the left mouse button.
   - **Pen Size** sets the stroke width.
   - **ERASER** switches between pen and eraser.
   - **RESET** restores the frame and clears the drawing.
2. **GENERATE MASK (1)** saves the frame with the contour (`outline_gabor_mask.png`), then fills the mask:
   - Gabor mapping: the inside of the contour becomes black and the outside takes the *Mask Color*.
   - Retinotopy: the inside takes the *Mask Color* and the outside becomes black.
3. **ACCEPT MASK (2)** saves the mask (`gabor_mask.png` or `retinotopy_mask.png`) and a black-and-white copy
   (`*_binarized.png`, with the region in white).
4. **Back** returns to the viewer.

| Tool | Function |
|---|---|
| Save | Saves the current canvas as an image (tif, png, jpg) |
| EXPORT VIDEO | Asks for an anatomical image (`.jpg`) and a colormap movie (`.avi`); writes the blend as `anatomy_colormap_<colormap>.avi` |
| Draw History | Fragmented analyses: paints the contours drawn on previous fragments |
| Mask Color / Contour Color | Colours of the mask fill and of the contour |
| SUPERIMPOSE TO ANATOMY | Draws the last contour, or all contours in the history, on an anatomical image (`.jpg`) |

### Intensity analysis

![Intensity analysis](docs/images/intensity_analysis.png)

**INTENSITY ANALYSIS** opens the current colormap frame in a drawing canvas.

1. Draw over one or two regions. Strokes more than 10 pixels apart horizontally count as separate regions.
2. Press **ACCEPT AREA**. The mean ΔF/F time course of the drawn pixels is plotted (first region red, second blue),
   saved as `intensity_over_time.png` (500 dpi) and opened.

The figure is formatted as a publication panel, with ticks but no tick labels:

- x axis: ticks at −60, 0, +60 and +120 frames from stimulus onset.
- y axis: ticks at −4, 0, 4 and 8 in ΔF/F × 10³ (−0.4 %, 0, 0.4 %, 0.8 %).

### Retinotopic mapping

<img src="docs/images/select_folder_retinotopy.png" width="600" alt="Folder selection, retinotopy">

1. **RETINOTOPIC MAPPING**, then select two folders:
   - **SELECT CALCIUM IMAGING FOLDER**: the recording folder.
   - **SELECT TTL FOLDER**: the stimulus folder.
2. Optional: **MODIFY PARAMS**.
3. **START ANALYSES**. When it ends, a separate figure shows the magnitude and phase maps of the four directions,
   and the viewer opens:

![Retinotopy viewer](docs/images/retinotopy_visualization.png)

The viewer has four panels:

- **Averaged Stack**.
- **Stimulus**: the stimulus movie, re-created from the `STIMULUS_*` parameters and synchronised with the response.
- **Colormap**: Parula, with the default retinotopy range.
- **Temptative Mask**.

At the bottom: play/pause, the Mask Curator button, time and slider.

The Mask Curator button opens the visual field sign map (`sign_map.jpg`; red = positive sign, blue = negative sign).
Draw the contour of the area of interest, then press **GENERATE MASK (1)** and **ACCEPT MASK (2)**. This saves
`retinotopy_mask.png` and `retinotopy_mask_binarized.png`.

<table>
<tr>
<td><img src="docs/images/mask_curator_sign_map.png" alt="Sign map"></td>
<td><img src="docs/images/mask_curator_generated_retinotopy.png" alt="Retinotopy mask"></td>
</tr>
<tr>
<td align="center">Sign map in the Mask Curator</td>
<td align="center">After GENERATE MASK (1)</td>
</tr>
</table>

### Prepare Mask

<img src="docs/images/prepare_mask_dialog.png" width="400" alt="Prepare Mask dialog">

1. **PREPARE MASK**, then:
   - **SELECT GABOR MASK FILE**: a `.png` Gabor mask.
   - **SELECT RETINOTOPIC MAP FILE**: a `.png` retinotopy mask.
2. **START MASK PREPARATION**. The three masks are displayed (empty space cropped below):

![Prepare Mask result](docs/images/prepare_mask_result.png)

Every pixel that is black in the Gabor mask is set to black in the retinotopic mask. The result is saved next to the
retinotopic mask as `overlay_mask.png`, plus `binary_mask.png` with the kept area in white. The Gabor file you
select decides the operation:

| Gabor file selected | Gabor-active region in that file | Result |
|---|---|---|
| `gabor_mask.png` | black | Retinotopic area **minus** the Gabor-active region (shown above) |
| `gabor_mask_binarized.png` | white | **Overlap** of the retinotopic area and the Gabor-active region |

Both masks must have the same size in pixels (same camera region and binning).

## Output files

All files are written to `<recording>/save_directory/`, except the Prepare Mask files, which go next to the selected
retinotopic mask.

| File | Written by | Content |
|---|---|---|
| `stack_time_aligned.npy` | Gabor, retinotopy | Trial-averaged ΔF/F stack (frames × height × width) |
| `stack_time_aligned.avi` | Gabor, retinotopy | The same stack as a movie (*Averaged Stack*) |
| `watershed_active_region.avi` | Gabor, retinotopy | Automatic segmentation of the responsive region (*Temptative Mask*) |
| `stimon_info.npy` | Gabor, retinotopy | Stimulus flag per frame (0 = baseline, 1 = stimulus on) |
| `run_log.txt` | Gabor, standard analysis | Per-trial log: stimulus onset, LED duty cycles, blue-only detection, dark frames, dropped trials |
| `validation_plot/iter_<n>/*.html` | Gabor, standard analysis | Interactive quality-control plots per trial: raw and processed analog lines, frame realignment |
| `fragmentation_info.npy` | Gabor | Whether the analysis was fragmented |
| `phase_magnitude_maps.png` | Retinotopy | Magnitude and phase maps of the four directions |
| `sign_map.jpg` | Retinotopy | Visual field sign map, used by the Mask Curator |
| `direction.csv` | Retinotopy | Order and length of the sweep directions |
| `retinotopic_stimulus.avi` | Retinotopy | Re-created stimulus movie (*Stimulus* panel) |
| `stack_time_aligned_colormap_<name>.avi`, `colormap_<name>_<min>_<max>.json` | Colormap selection | Colormap movie and its range |
| `outline_gabor_mask.png` | GENERATE MASK (1) | Canvas with the drawn contour (the same name is used for retinotopy) |
| `gabor_mask.png`, `gabor_mask_binarized.png` | ACCEPT MASK (2), Gabor | Mask (region black) and binary mask (region white) |
| `retinotopy_mask.png`, `retinotopy_mask_binarized.png` | ACCEPT MASK (2), retinotopy | Mask (region coloured) and binary mask (region white) |
| `intensity_over_time.png` | ACCEPT AREA | Intensity-analysis figure |
| `anatomy_colormap_<name>.avi` | EXPORT VIDEO | Colormap movie blended with the anatomical image |
| `overlay_mask.png`, `binary_mask.png` | Prepare Mask | Combined mask |

## Critical aspects

1. **Parameters must match the rig.** The stimulus and LED line indices and the two sampling rates control trial
   alignment and the assignment of frames to the blue and violet channels. Wrong values do not necessarily raise an
   error. Check them in the Defaults editor before the first analysis and after any change to the rig.
2. **Read `run_log.txt` and `validation_plot/` after every Gabor analysis.** Trials whose stimulus onset cannot be
   aligned to the frames, or that have no dark frames at the end, are dropped and the analysis continues with the
   others. If no trial is left (in a fragmented analysis: in any one fragment), the analysis stops with an error. The
   log reports the detected onset, LED duty cycles, blue-only detection, dark frames and every dropped trial.
   Fragmented analyses write neither file: dropped trials are reported only in the terminal that started the GUI.
3. **The last trial of each recording is not analysed** in the standard Gabor analysis.
4. **Re-running overwrites results.** A new analysis of the same folder replaces the movies, `stimon_info.npy` and
   the log in `save_directory`. Masks are not overwritten: if a mask file already exists, the new one gets a time
   stamp (`gabor_mask_YYYYMMDD_HHMMSS.png`). Select the intended file in Prepare Mask.
5. **GENERATE MASK (1) comes before ACCEPT MASK (2).** ACCEPT saves whatever is on the canvas; without GENERATE it
   saves the frame with the contour, not a mask.
6. **One closed contour per mask.** All points drawn since the last RESET form a single polygon. Use RESET to start a
   new contour.
7. **Mask polarity differs.** Gabor masks are black inside the contour; retinotopy masks are coloured inside. This
   decides what Prepare Mask computes (see the table in [Prepare Mask](#prepare-mask)).
8. **Colormap ranges are in ΔF/F × 10⁴**, and values outside the range are clipped. Use the same range when
   comparing recordings.
9. **Dark frames are required** at the end of every trial (see [Data organisation](#data-organisation)). A trial
   without them is dropped when this is detected: no dark frame among its last 10 frames, or blue and violet frames
   that can no longer be separated. Detection is not guaranteed, so make sure the acquisition always records the
   dark frames.
10. **Blue-only recordings** (violet line inactive) are detected automatically and analysed without hemodynamic
    correction. Check the *Blue Only* lines in `run_log.txt`.
11. **Analyses run in the GUI thread.** Wait for the progress dialog to close before using the window. The whole
    recording is processed in memory.
12. **Errors are reported, not fatal.** If an analysis stops with an error, a dialog shows the reason and the GUI
    stays open. The full traceback is printed in the terminal that started the GUI: keep it open while you work.

## License and third-party code

This project is distributed under the GNU General Public License v3.0; see [LICENSE](LICENSE).

- The stimulus re-creation code in `gui/main_window/calcium_imaging/utils/retinotopic_stimulus_generation/tools` is
  adapted from [retinotopic_mapping](https://github.com/zhuangjun1981/retinotopic_mapping) by Jun Zhuang
  (© 2016 Allen Institute, GPL-3.0); see the `NOTICE` file in that folder. If you use the retinotopic stimulus, also
  cite Zhuang et al. (2017), *An extended retinotopic map of mouse cortex*, eLife 6: e18372.
- Analog files are read with [wfield](https://github.com/jcouto/wfield) by Joao Couto (GPL-3.0).
