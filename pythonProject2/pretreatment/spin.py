import numpy as np
import cv2
import onnxruntime as ort

class ONNX4ClsPredictor:
    """4分类ONNX模型推理类 - 角度分类[0,90,180,270]"""
    def __init__(self):
        # 初始化固定参数，和你的原代码完全一致
        self.model_path = r"C:\Users\86195\Desktop\inference_4cls.onnx"
        self.class_names = ["0", "90", "180", "270"]
        self.input_size = (224, 224)
        # 初始化时加载模型，只加载一次，避免重复加载耗时
        self.sess = self._load_model()

    def _load_model(self):
        """私有方法：加载ONNX模型"""
        try:
            sess = ort.InferenceSession(self.model_path, providers=['CPUExecutionProvider'])
            print(f"✅ 模型加载成功: {self.model_path}")
            return sess
        except Exception as e:
            raise Exception(f"❌ 模型加载失败: {e}")

    def _preprocess(self, img_path):
        """私有方法：图片预处理，和你的原代码预处理逻辑完全一致"""
        img = cv2.imread(img_path)
        img = cv2.resize(img, self.input_size) / 255.0
        img = (img - [0.485, 0.456, 0.406]) / [0.229, 0.224, 0.225]
        img = img.transpose(2, 0, 1)[np.newaxis, ...].astype(np.float32)
        return img

    def predict(self, img_path):
        """公有方法：对外提供的预测接口，输入图片路径，返回预测结果"""
        # 预处理图片
        input_tensor = self._preprocess(img_path)
        # 获取模型输入输出名
        input_name = self.sess.get_inputs()[0].name
        output_name = self.sess.get_outputs()[0].name
        # 执行推理
        pred = self.sess.run([output_name], {input_name: input_tensor})[0][0]
        pred_idx = np.argmax(pred)
        # 封装结果
        result = {
            "预测角度": self.class_names[pred_idx],
            "置信度": round(pred[pred_idx], 4),
            "四个类别置信度": pred.tolist(),
            "预测索引": pred_idx
        }
        return result

# ------------------- 测试调用（和你的原代码测试逻辑一致） -------------------
if __name__ == "__main__":
    # 创建预测器实例
    predictor = ONNX4ClsPredictor()
    # 你的测试图片路径
    test_img_path = r"C:\Users\86195\Desktop\2025-04-10 201407.png"
    # 执行预测
    res = predictor.predict(test_img_path)
    # 打印结果
    print(f"预测类别：{res['预测角度']}，置信度：{res['置信度']}")