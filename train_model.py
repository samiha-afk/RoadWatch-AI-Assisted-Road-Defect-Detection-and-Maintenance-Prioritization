"""Fine-tune a YOLO pothole detector on a YOLO-format dataset.

Example:
  python train_model.py --data dataset/data.yaml --epochs 60 --device 0
The dataset must be obtained separately and its licence/attribution respected.
"""
import argparse
from pathlib import Path
from ultralytics import YOLO

p=argparse.ArgumentParser()
p.add_argument('--data',required=True,help='Path to YOLO dataset YAML')
p.add_argument('--model',default='yolo11n.pt')
p.add_argument('--epochs',type=int,default=60)
p.add_argument('--imgsz',type=int,default=640)
p.add_argument('--batch',default='auto')
p.add_argument('--device',default='0',help='0 for CUDA GPU, cpu for CPU')
p.add_argument('--name',default='roadwatch_local')
a=p.parse_args()
model=YOLO(a.model)
model.train(data=a.data,epochs=a.epochs,imgsz=a.imgsz,batch=a.batch,device=a.device,name=a.name,project='training_runs')
print('Training finished. Copy training_runs/roadwatch_local/weights/best.pt into weights/ and set ROADWATCH_MODEL_FILE=best.pt.')
