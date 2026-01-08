import onnxruntime as ort
import cv2
import numpy as np

# 加载 ONNX 模型
onnx_model_path = "C:/Users/86195/Desktop/PicoDetlayout1xtable.onnx"
session = ort.InferenceSession(onnx_model_path)

# 读取输入图像并进行预处理
image_path = r"C:\Users\86195\Downloads\_2-1-2026_204611_.jpeg"  # 输入图像路径
img = cv2.imread(image_path)

# 调整图像尺寸为模型输入尺寸 [800, 608]
img_resized = cv2.resize(img, (608, 800))

# 转换为 RGB 并归一化 (假设模型是 RGB 输入)
img_rgb = cv2.cvtColor(img_resized, cv2.COLOR_BGR2RGB)
img_rgb = img_rgb.astype(np.float32) / 255.0  # 归一化

# 转换图像为模型要求的形状 [batch_size, channels, height, width]
img_input = np.transpose(img_rgb, (2, 0, 1))  # (3, 800, 608)
img_input = np.expand_dims(img_input, axis=0)  # 扩展为 (1, 3, 800, 608)

# 创建 scale_factor 输入（假设是固定的，1.0，1.0）
scale_factor = np.array([[1.0, 1.0]], dtype=np.float32)

# 获取模型输入名
input_names = [input.name for input in session.get_inputs()]
print("Model Input Names:", input_names)

# 进行推理
outputs = session.run(None, {"image": img_input, "scale_factor": scale_factor})

# 输出1 (表格框信息)，输出2 (检测到的表格数量)
output_1 = outputs[0]
output_2 = outputs[1]

print(f"Output 1 (multiclass_nms3_0.tmp_0): {output_1}")
print(f"Output 2 (multiclass_nms3_0.tmp_2): {output_2[0]}")

# 输出表格框信息
table_boxes = output_1
print(f"Detected Table Boxes Shape: {table_boxes.shape}")
print(f"Detected Table Boxes Data: {table_boxes}")

# 设置置信度阈值来判断是否有表格
confidence_threshold = 0.3
detected_table = False

# 判断是否有表格框
for box in table_boxes:
    confidence = box[1]  # 获取置信度
    if confidence > confidence_threshold:
        detected_table = True
        print(f"Detected a table with confidence: {confidence}")
        break

if detected_table:
    print("检测到表格！")
else:
    print("未检测到表格。")
