
from http.server import BaseHTTPRequestHandler, HTTPServer
import cgi
import json
import requests
from urllib.parse import urlparse
import gc
import atexit
from ocr import ImageTextRecognizer
class SimpleHTTPRequestHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        # 处理 GET 请求
        self.send_response(200)
        self.send_header('Content-type', 'text/html')
        self.end_headers()
        self.wfile.write(b"Hello, this is a simple HTTP server!")

    def do_POST(self):
        if self.path == "/upload":
            content_type = self.headers.get('Content-Type')
            if not content_type:
                self.send_response(400)
                self.send_header('Content-type', 'text/plain')
                self.end_headers()
                self.wfile.write(b"Content-Type header not found")
                return

            # 检查是否是 multipart/form-data 类型
            if not content_type.startswith('multipart/form-data'):
                self.send_response(400)
                self.send_header('Content-type', 'text/plain')
                self.end_headers()
                self.wfile.write(b"Unsupported Content-Type")
                return

            # 解析 multipart/form-data
            boundary = content_type.split('boundary=')[-1]
            remainbytes = int(self.headers.get('Content-Length', 0))
            line = self.rfile.readline()
            remainbytes -= len(line)
            if not boundary.encode() in line:
                self.send_response(400)
                self.send_header('Content-type', 'text/plain')
                self.end_headers()
                self.wfile.write(b"Content NOT begin with boundary")
                return

            file_data = None
            url = None
            while remainbytes > 0:
                line = self.rfile.readline()
                remainbytes -= len(line)
                fn = None
                if not line:
                    break

                disposition = cgi.parse_header(line.decode('utf-8'))[1]
                if disposition.get('name', '') == 'file':
                    fn = disposition.get('filename')
                    if not fn:
                        continue
                    line = self.rfile.readline()
                    remainbytes -= len(line)
                    line = self.rfile.readline()
                    remainbytes -= len(line)
                    if not boundary.encode() in line:
                        file_data = self.rfile.read(remainbytes)
                        remainbytes = 0
                    else:
                        remainbytes -= len(line)
                        file_data = self.rfile.read(remainbytes)
                        remainbytes = 0
                elif disposition.get('name', '') == 'url':
                    url = self.rfile.readline().decode('utf-8').strip()
                    remainbytes -= len(line)

            if not file_data and not url:
                self.send_response(400)
                self.send_header('Content-type', 'text/plain')
                self.end_headers()
                self.wfile.write(b"File data or URL not found")
                return

            # 如果没有文件数据，尝试从 URL 获取文件
            if not file_data and url:
                try:
                    response = requests.get(url)
                    if response.status_code == 200:
                        file_data = response.content
                    else:
                        self.send_response(400)
                        self.send_header('Content-type', 'text/plain')
                        self.end_headers()
                        self.wfile.write(f"Failed to fetch file from URL: {url}".encode('utf-8'))
                        return
                except Exception as e:
                    self.send_response(400)
                    self.send_header('Content-type', 'text/plain')
                    self.end_headers()
                    self.wfile.write(f"Error fetching file from URL: {str(e)}".encode('utf-8'))
                    return

            # 处理文件数据
            try:
                # 根据文件后缀名判断是图片还是 PDF
                file_extension = urlparse(url).path.split('.')[-1].lower() if url else fn.split('.')[-1].lower()
                if file_extension in ['jpg', 'jpeg', 'png', 'bmp']:

                    ocr1 = ImageTextRecognizer(file_data)
                    ocr1.recognize_text_in_image()
                    result = ocr1.recognized_text_custom

                elif file_extension in ['pdf']:
                    import app
                    imgs = app.pdf_to_image_list(file_data)
                    result = app.Chart_conversion(imgs).do()

                    del app
                    gc.collect()
                else:
                    self.send_response(400)
                    self.send_header('Content-type', 'text/plain')
                    self.end_headers()
                    self.wfile.write(f"Unsupported file type: {file_extension}".encode('utf-8'))
                    atexit.register(self.do_POST)
                    return
            except Exception as e:
                self.send_response(500)
                self.send_header('Content-type', 'text/plain')
                self.end_headers()
                self.wfile.write(f"Error processing file: {str(e)}".encode('utf-8'))
                atexit.register(self.do_POST)
                return

            # 返回结果
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({'result': result}).encode('utf-8'))
            atexit.register(self.do_POST)

        else:
            self.send_response(404)
            self.send_header('Content-type', 'text/plain')
            self.end_headers()
            self.wfile.write(b"Endpoint not found")
            atexit.register(self.do_POST)








def run_server(port=8000):


    server_address = ('', port)
    httpd = HTTPServer(server_address, SimpleHTTPRequestHandler)
    print(f"Starting HTTP server on port {port}...")

    httpd.serve_forever()


if __name__ == "__main__":
    run_server()