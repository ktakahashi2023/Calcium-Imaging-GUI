import numpy as np
import cv2
import matplotlib.pyplot as plt

stack_time_aligned = np.load(os.path.join(self.save_directory, 'stack_time_aligned.npy')) * 10 ** 3

cap = cv2.VideoCapture(os.path.join(self.save_directory, 'stack_time_aligned.avi'))
fps = cap.get(cv2.CAP_PROP_FPS)
duration = np.int32(np.ceil(stack_time_aligned.shape[0] / fps))
del cap, fps

pixel_coords = np.array(self.drawn_pixels_coord)
diff = np.diff(pixel_coords, axis=0)
pos = np.where(np.abs(diff[:, 0]) > 10)[0]
pos = np.append(pos, [pixel_coords.shape[0]])

pixels_to_plot = np.empty([pos.size, 2], dtype=np.int32)
for count, idx in enumerate(pos):
    if count == 0:
        pixel_coord = pixel_coords[:idx, :]
    else:
        pixel_coord = pixel_coords[pos[count - 1]: idx, :]

    x: list = np.int32(np.mean(pixel_coord[:, 0]))
    y: list = np.int32(np.mean(pixel_coord[:, 1]))
    pixels_to_plot[count, :] = x, y

del pixel_coord, pixel_coords, diff, pos, count, idx, x, y

stimon_info: npt.NDArray = np.load(os.path.join(self.save_directory, 'stimon_info.npy'))
stimon_info = np.where(stimon_info == 1)[0]

fig, ax = plt.subplots(1, 1, layout='tight')

to_plot = stack_time_aligned[:, x, y]

ax.plot(to_plot, color='k')

ax.axvspan(min(stimon_info), max(stimon_info), color='r', alpha=0.1)

ax.tick_params(axis='both', labelsize=14)

x_ticks = np.linspace(0, to_plot.shape[0] - 1, 5)
x_labels = list(map(str, np.linspace(0, duration, 5)))

ax.set_xticks(x_ticks)
ax.set_xticklabels(x_labels)

ax.set_xlabel('Time (s)', fontsize=18)
ax.set_ylabel("ΔF/F", fontsize=18)

save_name = os.path.join(self.save_directory, f'intensity_over_time.png')

fig.savefig(save_name, dpi=500)

os.startfile(save_name)

fig.show()