# qt_frontend_modern.py
import sys
import os
import cv2
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QFileDialog, QComboBox,
    QTextEdit, QScrollArea, QSpinBox, QGroupBox, QMessageBox
)
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QPixmap, QImage, QFont, QDragEnterEvent, QDropEvent

from app import pdf_to_image_list, ChartConversion
from multiprocessing import freeze_support
SUPPORTED_IMG_FORMATS = ('.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.tif')
SUPPORTED_PDF_FORMATS = ('.pdf',)
ALL_SUPPORTED_FORMATS = [fmt.lower() for fmt in SUPPORTED_IMG_FORMATS + SUPPORTED_PDF_FORMATS]

# ---------------------- 转换线程 ----------------------
class ConversionThread(QThread):
    log_signal = pyqtSignal(str)
    finish_signal = pyqtSignal(list)

    def __init__(self, input_file, outfile_name, rotate_angle, start_page, end_page):
        super().__init__()
        self.input_file = input_file
        self.outfile_name = outfile_name
        self.rotate_angle = rotate_angle
        self.start_page = start_page
        self.end_page = end_page

    def run(self):
        try:
            converter = ChartConversion(
                input_file=self.input_file,
                outfile_name=self.outfile_name,
                manual_rotate_angle=self.rotate_angle,
                start_page=self.start_page,
                end_page=self.end_page,
                temp_dir='./temp_images/'  # 添加临时文件夹路径
            )
            result = converter.do(log_callback=self.log_signal.emit)
            self.finish_signal.emit(result)
        except Exception as e:
            self.log_signal.emit(f"转换异常：{str(e)}")
            self.finish_signal.emit([])
# ---------------------- 主窗口 ----------------------
class TableConverterWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("PDF/图片转表格工具")
        self.setGeometry(100, 100, 1200, 800)
        self.setAcceptDrops(True)

        self.selected_file = ""
        self.image_list = []
        self.current_preview_idx = 0
        self.output_path = "output.xlsx"
        self.font = QFont("微软雅黑", 10)
        self.setFont(self.font)

        # 中心布局
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout(central_widget)

        # 左侧面板
        left_panel = QWidget()
        left_panel.setFixedWidth(400)
        left_layout = QVBoxLayout(left_panel)
        main_layout.addWidget(left_panel)

        # 文件选择
        file_group = QGroupBox("文件选择（支持拖拽）")
        file_layout = QVBoxLayout(file_group)
        self.file_edit = QLineEdit()
        self.file_edit.setReadOnly(True)
        file_layout.addWidget(self.file_edit)
        file_btn = QPushButton("选择文件")
        file_btn.clicked.connect(self.select_file)
        file_layout.addWidget(file_btn)
        left_layout.addWidget(file_group)

        # 参数配置
        param_group = QGroupBox("转换参数")
        param_layout = QVBoxLayout(param_group)

        self.rotate_combo = QComboBox()
        self.rotate_combo.addItems(["不旋转", "顺时针90度", "逆时针90度", "180度"])
        param_layout.addWidget(QLabel("旋转角度："))
        param_layout.addWidget(self.rotate_combo)

        self.start_page_spin = QSpinBox()
        self.start_page_spin.setMinimum(1)
        self.start_page_spin.setMaximum(999)
        self.start_page_spin.setValue(1)
        param_layout.addWidget(QLabel("起始页码（从1开始）："))
        param_layout.addWidget(self.start_page_spin)

        self.end_page_spin = QSpinBox()
        self.end_page_spin.setMinimum(1)
        self.end_page_spin.setMaximum(999)
        self.end_page_spin.setValue(1)
        param_layout.addWidget(QLabel("结束页码（包含）："))
        param_layout.addWidget(self.end_page_spin)

        self.outfile_edit = QLineEdit(self.output_path)
        param_layout.addWidget(QLabel("输出文件路径："))
        param_layout.addWidget(self.outfile_edit)

        outfile_btn = QPushButton("选择保存路径")
        outfile_btn.clicked.connect(self.select_outfile)
        param_layout.addWidget(outfile_btn)

        left_layout.addWidget(param_group)

        # 操作按钮
        btn_layout = QHBoxLayout()
        self.preview_btn = QPushButton("预览")
        self.preview_btn.clicked.connect(self.update_preview)
        self.preview_btn.setEnabled(False)
        self.convert_btn = QPushButton("开始转换")
        self.convert_btn.clicked.connect(self.start_conversion)
        self.convert_btn.setEnabled(False)
        clear_btn = QPushButton("清空")
        clear_btn.clicked.connect(self.clear_all)
        btn_layout.addWidget(self.preview_btn)
        btn_layout.addWidget(self.convert_btn)
        btn_layout.addWidget(clear_btn)
        left_layout.addLayout(btn_layout)
        left_layout.addStretch()

        # 右侧：预览 + 日志
        right_layout = QVBoxLayout()
        main_layout.addLayout(right_layout)

        preview_group = QGroupBox("文件预览")
        preview_layout = QVBoxLayout(preview_group)
        self.preview_label = QLabel("暂无预览")
        self.preview_label.setAlignment(Qt.AlignCenter)
        self.preview_label.setStyleSheet("border:1px solid #ccc;")
        self.preview_label.setMinimumHeight(400)
        preview_layout.addWidget(self.preview_label)

        preview_ctrl = QHBoxLayout()
        self.prev_btn = QPushButton("上一页")
        self.prev_btn.clicked.connect(self.prev_page)
        self.next_btn = QPushButton("下一页")
        self.next_btn.clicked.connect(self.next_page)
        self.page_label = QLabel("页码：0/0")
        self.page_label.setAlignment(Qt.AlignCenter)
        preview_ctrl.addWidget(self.prev_btn)
        preview_ctrl.addWidget(self.page_label)
        preview_ctrl.addWidget(self.next_btn)
        preview_layout.addLayout(preview_ctrl)
        right_layout.addWidget(preview_group)

        log_group = QGroupBox("日志")
        log_layout = QVBoxLayout(log_group)
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        log_layout.addWidget(self.log_text)
        right_layout.addWidget(log_group)

        self.status_bar = self.statusBar()
        self.status_bar.showMessage("就绪 - 支持拖拽PDF/图片文件到窗口")

    # ---------------------- 拖拽 ----------------------
    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls():
            file_path = event.mimeData().urls()[0].toLocalFile()
            ext = os.path.splitext(file_path)[1].lower()
            if ext in ALL_SUPPORTED_FORMATS:
                event.acceptProposedAction()
                self.status_bar.showMessage(f"即将加载 {file_path}")
            else:
                event.ignore()
        else:
            event.ignore()

    def dropEvent(self, event: QDropEvent):
        if event.mimeData().hasUrls():
            file_path = event.mimeData().urls()[0].toLocalFile()
            self.load_file(file_path)

    def select_file(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择文件", "",
            f"所有支持文件 (*{','.join(ALL_SUPPORTED_FORMATS)})"
        )
        if file_path:
            self.load_file(file_path)

    def load_file(self, file_path):
        self.clear_all()
        self.selected_file = file_path
        self.file_edit.setText(file_path)
        try:
            if file_path.lower().endswith(SUPPORTED_PDF_FORMATS):
                # 使用新的方法加载 PDF 文件并返回临时文件路径
                self.temp_files = pdf_to_image_list(file_path, dpi=200, temp_dir='./temp_images/')
                self.image_list = self.temp_files  # 存储路径列表，而不是图像数据
            else:
                self.image_list = [file_path]  # 直接使用图片路径

            self.start_page_spin.setMaximum(len(self.image_list))
            self.end_page_spin.setMaximum(len(self.image_list))
            self.end_page_spin.setValue(len(self.image_list))

            # 默认输出路径为 PDF 所在目录
            dir_path = os.path.dirname(file_path)
            self.output_path = os.path.join(dir_path, "output.xlsx")
            self.outfile_edit.setText(self.output_path)

            self.current_preview_idx = 0
            self.update_preview()  # 预览直接使用路径
            self.preview_btn.setEnabled(True)
            self.convert_btn.setEnabled(True)
            self.log_text.append(f"加载成功，共 {len(self.image_list)} 页")
            self.status_bar.showMessage(f"成功加载 {len(self.image_list)} 页")
        except Exception as e:
            QMessageBox.critical(self, "加载失败", str(e))

    # ---------------------- 保存路径 ----------------------
    def select_outfile(self):
        file_path, _ = QFileDialog.getSaveFileName(
            self, "保存Excel文件", self.output_path,
            "Excel文件 (*.xlsx)"
        )
        if file_path:
            if not file_path.lower().endswith(".xlsx"):
                file_path += ".xlsx"
            self.output_path = file_path
            self.outfile_edit.setText(self.output_path)

    # ---------------------- 预览 ----------------------
    def update_preview(self):
        if not self.image_list:
            return
        img_path = self.image_list[self.current_preview_idx]  # 获取路径
        if img_path.lower().endswith(SUPPORTED_PDF_FORMATS):
            # 对于PDF文件，通过临时图像路径加载
            img = cv2.imread(img_path)
        else:
            img = cv2.imread(img_path)  # 对于单张图片，直接读取路径

        if img is None:
            return

        rgb_img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb_img.shape
        qt_img = QImage(rgb_img.data, w, h, ch * w, QImage.Format_RGB888)
        pixmap = QPixmap.fromImage(qt_img).scaled(
            self.preview_label.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation
        )
        self.preview_label.setPixmap(pixmap)
        self.page_label.setText(f"页码：{self.current_preview_idx + 1}/{len(self.image_list)}")
        self.prev_btn.setEnabled(self.current_preview_idx > 0)
        self.next_btn.setEnabled(self.current_preview_idx < len(self.image_list) - 1)

    def prev_page(self):
        if self.current_preview_idx > 0:
            self.current_preview_idx -= 1
            self.update_preview()

    def next_page(self):
        if self.current_preview_idx < len(self.image_list) - 1:
            self.current_preview_idx += 1
            self.update_preview()

    # ---------------------- 转换 ----------------------
    def start_conversion(self):
        if not self.selected_file:
            QMessageBox.warning(self, "警告", "请先加载文件")
            return

        outfile = self.outfile_edit.text().strip()
        if not outfile:
            QMessageBox.warning(self, "警告", "请输入输出文件路径")
            return

        rotate_map = {
            0: None,
            1: cv2.ROTATE_90_CLOCKWISE,
            2: cv2.ROTATE_90_COUNTERCLOCKWISE,
            3: cv2.ROTATE_180
        }
        rotate_angle = rotate_map[self.rotate_combo.currentIndex()]

        # 从1开始，内部索引处理
        start_page = self.start_page_spin.value() - 1
        end_page = self.end_page_spin.value()  # 包含用户选择页，无需减1

        if start_page >= end_page:
            QMessageBox.warning(self, "警告", "起始页码必须小于结束页码")
            return
        if end_page > len(self.image_list):
            QMessageBox.warning(self, "警告", f"结束页码不能超过总页数 {len(self.image_list)}")
            return

        self.convert_btn.setEnabled(False)
        self.log_text.append("=" * 50)
        self.log_text.append("🚀 开始转换...")

        self.thread = ConversionThread(
            input_file=self.selected_file,
            outfile_name=outfile,
            rotate_angle=rotate_angle,
            start_page=start_page,
            end_page=end_page
        )
        self.thread.log_signal.connect(self.log_text.append)
        self.thread.finish_signal.connect(self.on_conversion_finish)
        self.thread.start()
        self.status_bar.showMessage("转换中...")

    def on_conversion_finish(self, result):
        self.convert_btn.setEnabled(True)
        if result:
            QMessageBox.information(self, "完成", f"✅ 转换成功，共提取 {len(result)} 条数据")
            self.status_bar.showMessage(f"转换完成，输出文件：{self.outfile_edit.text()}")
        else:
            QMessageBox.warning(self, "完成", "⚠️ 转换完成但未提取到数据")
            self.status_bar.showMessage("转换完成（无数据）")

    # ---------------------- 清空 ----------------------
    def clear_all(self):
        self.selected_file = ""
        self.image_list = []
        self.current_preview_idx = 0
        self.file_edit.clear()
        self.outfile_edit.setText(self.output_path)
        self.rotate_combo.setCurrentIndex(0)
        self.start_page_spin.setValue(1)
        self.end_page_spin.setValue(1)
        self.log_text.clear()
        self.preview_label.setText("暂无预览")
        self.page_label.setText("页码：0/0")
        self.preview_btn.setEnabled(False)
        self.convert_btn.setEnabled(False)
        self.status_bar.showMessage("就绪 - 支持拖拽PDF/图片文件到窗口")

if __name__ == "__main__":
    sys.stdout = open('output.txt', 'w')  # 仅在打包时添加手动重定向
    sys.stderr = open('error.txt', 'w')  # 仅在打包时添加手动重定向
    freeze_support()
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps)
    app = QApplication(sys.argv)
    window = TableConverterWindow()
    window.show()
    sys.exit(app.exec_())
