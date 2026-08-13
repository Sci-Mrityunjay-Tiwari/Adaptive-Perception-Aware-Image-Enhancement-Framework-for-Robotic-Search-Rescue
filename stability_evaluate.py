import os
import cv2
import numpy as np

DATA_ROOT = os.path.expanduser('~/sar_ws/data')

conditions = ['lowlight', 'fog_lowlight']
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

for cond in conditions:
    for var in variants:
        folder = os.path.join(DATA_ROOT, cond, var)
        files = sorted([f for f in os.listdir(folder) if f.endswith('.png')])

        edges, grads, conts = [], [], []

        for f in files:
            img = cv2.imread(os.path.join(folder, f))
            if img is None:
                continue
            edges.append(edge_count(img))
            grads.append(mean_gradient(img))
            conts.append(contrast(img))

        print(f'{cond},{var},'
              f'{np.std(edges):.2f},'
              f'{np.std(grads):.2f},'
              f'{np.std(conts):.2f}')
