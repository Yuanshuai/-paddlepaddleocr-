import os
import fitz  # PyMuPDF
import multiprocessing
from pipelines.ppocr_table_rec import PPOCRTableRec
from pipelines.utils.utility import handle_html2excel


class ChartConversion:
    def __init__(self, input_file, outfile_name="output.xlsx", manual_rotate_angle=None,
                 start_page=0, end_page=None, dpi=100, processes=1, temp_dir='./temp_images/'):
        """
        input_file: PDF 或 图片路径
        manual_rotate_angle: cv2 旋转角度，如 cv2.ROTATE_90_CLOCKWISE
        start_page, end_page: 处理的页码区间
        dpi: 图像分辨率
        processes: 进程池的进程数
        temp_dir: 临时图像保存的目录（固定的相对路径）
        """
        self.input_file = input_file
        self.outfile_name = outfile_name
        self.manual_rotate_angle = manual_rotate_angle
        self.start_page = start_page
        self.end_page = end_page
        self.dpi = dpi
        self.processes = processes
        self.temp_dir = temp_dir
        self.excel_utils = None  # If necessary, replace with the appropriate class for Excel utils
        self.header = None
        self.final_results = []

        # 加载图片列表（仅获取路径，不加载到内存）
        if str(input_file).lower().endswith(".pdf"):
            self.img_files = self.pdf_to_image_list(input_file, dpi=self.dpi, temp_dir=self.temp_dir)
        else:
            self.img_files = [input_file]  # 单张图片直接使用文件路径

        if self.end_page is None or self.end_page > len(self.img_files):
            self.end_page = len(self.img_files)

    def pdf_to_image_list(self, pdf_file, dpi=100, temp_dir='./temp_images/'):
        """
        支持 PDF 转 OpenCV 图像列表
        每个图像保存为临时文件，并通过文件路径来处理图像
        """
        if isinstance(pdf_file, (bytes, bytearray)):
            pdf_document = fitz.open(stream=pdf_file, filetype="pdf")
        elif hasattr(pdf_file, "read"):
            pdf_document = fitz.open(stream=pdf_file.read(), filetype="pdf")
        else:
            pdf_document = fitz.open(pdf_file)

        # 获取绝对路径
        temp_dir = os.path.abspath(temp_dir)
        print(f"临时图像目录: {temp_dir}")

        # 确保目录存在
        os.makedirs(temp_dir, exist_ok=True)

        # 检查临时文件夹是否成功创建
        if not os.path.exists(temp_dir):
            print(f"目录创建失败: {temp_dir}")
            return []  # 返回空列表

        temp_files = []
        try:
            for page in pdf_document:
                pix = page.get_pixmap(dpi=dpi)
                temp_file = os.path.join(temp_dir, f"page_{page.number}.png")
                print(f"正在保存图像文件: {temp_file}")  # 打印每个保存的临时文件路径
                pix.save(temp_file)  # 将图像保存为临时文件
                temp_files.append(temp_file)
        finally:
            pdf_document.close()

        return temp_files  # 返回临时文件路径列表

    def process_page(self, idx, result_dict):
        """
        处理每一页，OCR 和表格检测
        """
        image_path = self.img_files[idx]

        # Use PPOCR for table recognition
        ppocr = PPOCRTableRec("./configs/ch_ppocr_table_rec.yaml")
        result, time_dict = ppocr.predict(image_path)

        # Convert result to Excel format
        excel_data = handle_html2excel(result)

        # Save Excel result
        result_filename = f"table/result_page_{idx}.xlsx"
        with open(result_filename, 'wb') as f:
            f.write(excel_data)

        print(f"[INFO] Result saved to {result_filename}")
        print(f"[INFO] Time cost: {time_dict}")

        result_dict[idx] = result_filename

    def do(self, log_callback=None):
        """
        统一处理所有页或单图，最终一次性写入 Excel
        """
        manager = multiprocessing.Manager()
        result_dict = manager.dict()  # 用于存储处理结果

        for idx in range(self.start_page, self.end_page):
            self.process_page(idx, result_dict)

            # Log progress
            if log_callback:
                log_callback(f"Processing page {idx + 1} completed")

        # All pages processed, now handle final Excel saving (if needed)
        if log_callback:
            log_callback(f"Conversion completed. Output files: {list(result_dict.values())}")

        return result_dict


# Usage example
if __name__ == '__main__':
    chart_converter = ChartConversion(
        input_file=r"C:\path\to\your\pdf_file.pdf",  # Replace with your PDF path
        outfile_name="output.xlsx",
        start_page=0,
        end_page=5,  # Example: Process first 5 pages
        dpi=150,
        processes=2,
        temp_dir='./temp_images/'
    )
    chart_converter.do(log_callback=print)
