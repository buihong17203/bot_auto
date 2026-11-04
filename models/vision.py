"""
Module Vision & YOLO Object Detection.
Tuong thich tai lieu: TOOLS_LIBS_FUNCTIONS.md (Phan 3)
"""

import os
import cv2
import numpy as np
import onnxruntime as ort
import yaml
from .config import DEFAULT_ONNX_MODEL, CLASSES_YAML

class YOLODetector:
    def __init__(self, model_path: str = None, classes_path: str = None, conf_threshold: float = 0.4, nms_threshold: float = 0.45):
        self.model_path = model_path or DEFAULT_ONNX_MODEL
        self.classes_path = classes_path or CLASSES_YAML
        self.conf_threshold = conf_threshold
        self.nms_threshold = nms_threshold
        
        # Load classes dictionary
        self.classes = self._load_classes(self.classes_path)
        
        # Initialize ONNX Runtime Inference Session
        providers = ['CPUExecutionProvider']
        if 'CUDAExecutionProvider' in ort.get_available_providers():
            providers.insert(0, 'CUDAExecutionProvider')
        elif 'DmlExecutionProvider' in ort.get_available_providers():
            providers.insert(0, 'DmlExecutionProvider')

        self.session = ort.InferenceSession(self.model_path, providers=providers)
        self.input_name = self.session.get_inputs()[0].name
        self.input_shape = self.session.get_inputs()[0].shape  # (1, 3, H, W)
        self.img_size = (self.input_shape[2] if isinstance(self.input_shape[2], int) else 640,
                         self.input_shape[3] if isinstance(self.input_shape[3], int) else 640)

    def _load_classes(self, path: str):
        if path and os.path.exists(path):
            try:
                with open(path, 'r', encoding='utf-8') as f:
                    data = yaml.safe_load(f)
                    if isinstance(data, dict):
                        return data.get('names', data)
                    elif isinstance(data, list):
                        return {i: name for i, name in enumerate(data)}
            except Exception:
                pass
        return {}

    def preprocess(self, image: np.ndarray):
        """Chuan hoa anh: Resize, doi he mau BGR sang RGB va tao Tensor (1, 3, H, W)"""
        h_orig, w_orig = image.shape[:2]
        resized = cv2.resize(image, self.img_size, interpolation=cv2.INTER_LINEAR)
        rgb = cv2.cvtColor(resized, cv2.COLOR_BGR2RGB)
        tensor = rgb.astype(np.float32) / 255.0
        tensor = np.transpose(tensor, (2, 0, 1))
        tensor = np.expand_dims(tensor, axis=0)
        return tensor, w_orig, h_orig

    def detect(self, image: np.ndarray):
        """
        Nhan dien doi tuong trong anh.
        Tra ve list cac dict: {
            'class_id': int,
            'class_name': str,
            'confidence': float,
            'box': [x1, y1, x2, y2],
            'center': (cx, cy)  # Toa do de truyen thang vao input_tap cua ADB
        }
        """
        tensor, w_orig, h_orig = self.preprocess(image)
        outputs = self.session.run(None, {self.input_name: tensor})
        output = outputs[0]  # shape: (1, 4+num_classes, num_boxes) or (1, num_boxes, 4+num_classes)

        if output.shape[1] < output.shape[2]:
            output = np.transpose(output[0], (1, 0))  # -> (num_boxes, 4+num_classes)
        else:
            output = output[0]

        boxes = []
        confidences = []
        class_ids = []
        x_scale = w_orig / self.img_size[1]
        y_scale = h_orig / self.img_size[0]

        for pred in output:
            box = pred[:4]
            scores = pred[4:]
            class_id = int(np.argmax(scores))
            confidence = float(scores[class_id])

            if confidence >= self.conf_threshold:
                cx, cy, w, h = box
                x1 = int((cx - w / 2) * x_scale)
                y1 = int((cy - h / 2) * y_scale)
                w_box = int(w * x_scale)
                h_box = int(h * y_scale)

                boxes.append([x1, y1, w_box, h_box])
                confidences.append(confidence)
                class_ids.append(class_id)

        # Non-Maximum Suppression triet tieu cac khung trung lap
        indices = cv2.dnn.NMSBoxes(boxes, confidences, self.conf_threshold, self.nms_threshold)
        results = []
        if len(indices) > 0:
            for i in indices.flatten():
                x1, y1, w_box, h_box = boxes[i]
                x2 = x1 + w_box
                y2 = y1 + h_box
                cx = x1 + w_box // 2
                cy = y1 + h_box // 2
                cid = class_ids[i]
                cname = self.classes.get(cid, str(cid))
                results.append({
                    'class_id': cid,
                    'class_name': cname,
                    'confidence': confidences[i],
                    'box': [x1, y1, x2, y2],
                    'center': (cx, cy)
                })

        return results
