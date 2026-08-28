import os
import cv2
import numpy as np
import csv

DATA_ROOT = os.path.expanduser('~/sar_ws/data_final_v2')

conditions = ['clear', 'fog', 'lowlight', 'fog_lowlight']
variants = ['raw', 'adaptive']

def edge_count(img):
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    edges = cv2.Canny(gray, 50, 150)
    return np.sum(edges > 0)

def mean_gradient(img):
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    gx = cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(gray, cv2.CV_32F, 0, 1, ksize=3)
    mag = np.sqrt(gx**2 + gy**2)
    return np.mean(mag)

def contrast(img):
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    return np.std(gray)

rows = []

for cond in conditions:
    for var in variants:
        folder = os.path.join(DATA_ROOT, cond, var)

        if not os.path.exists(folder):
            print(f'[WARN] Missing folder: {folder}')
            continue

        files = sorted([
    f for f in os.listdir(folder)
    if f.lower().endswith(('.png', '.jpg', '.jpeg'))
])

        if len(files) == 0:
            print(f'[WARN] Empty folder: {folder}')
            continue

        edge_vals = []
        grad_vals = []
        cont_vals = []

        for f in files:
            path = os.path.join(folder, f)
            img = cv2.imread(path)

            if img is None:
                print(f'[WARN] Failed to read image: {path}')
                continue

            edge_vals.append(edge_count(img))
            grad_vals.append(mean_gradient(img))
            cont_vals.append(contrast(img))

        if len(edge_vals) == 0:
            print(f'[WARN] No valid images in: {folder}')
            continue

        rows.append([
            cond,
            var,
            float(np.mean(edge_vals)),
            float(np.mean(grad_vals)),
            float(np.mean(cont_vals))
        ])

with open('results_metrics.csv', 'w', newline='') as f:
    writer = csv.writer(f)
    writer.writerow([
        'Condition',
        'Variant',
        'Mean_Edge_Count',
        'Mean_Gradient',
        'Contrast_STD'
    ])
    writer.writerows(rows)

print('[INFO] Saved results_metrics.csv with', len(rows), 'rows')

