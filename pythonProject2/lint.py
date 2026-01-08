import requests
import os
import mimetypes

def upload_file(file_path, server_url):
    """
    向服务器上传文件，使用 multipart/form-data 格式
    :param file_path: 要上传的文件路径
    :param server_url: 服务器的 URL
    """
    # 检查文件是否存在
    if not os.path.exists(file_path):
        print(f"错误：文件不存在: {file_path}")
        return

    # 获取文件名和 MIME 类型
    file_name = os.path.basename(file_path)
    mime_type, _ = mimetypes.guess_type(file_path)
    mime_type = mime_type or "application/octet-stream"  # 默认为二进制流

    # 构造 multipart/form-data 数据
    try:
        with open(file_path, 'rb') as file:
            # 创建文件对象
            files = {
                'file': (file_name, file, mime_type)
            }

            # 可以添加额外的表单字段
            data = {
                'filename': file_name,
                'upload_type': 'document'
            }

            # 发送 POST 请求
            try:
                response = requests.post(server_url, files=files, data=data)
                # 检查响应状态
                if response.status_code == 200:
                    print("文件上传成功!")
                    try:
                        print("服务器返回结果:")
                        print(response.json())
                    except ValueError:
                        print("服务器返回非 JSON 数据:")
                        print(response.text)
                else:
                    print(f"文件上传失败，状态码: {response.status_code}")
                    print(f"服务器返回: {response.text}")
            except requests.exceptions.RequestException as e:
                print(f"请求失败: {e}")
    except IOError as e:

        print(f"无法打开文件: {e}")

if __name__ == "__main__":
    # 硬编码的文件路径和服务器 URL
    file_path =r"C:\Users\86195\Downloads\桂信教〔2024〕154号关于公布2024年度校级“创新性应用型课程综合改革项目”立项的通知.pdf" # 替换为你的文件路径
    server_url = "http://localhost:8000/upload"  # 替换为你的服务器 URL

    # 检查文件路径是否有效
    if not os.path.exists(file_path):
        print(f"错误：文件不存在: {file_path}")
    else:
        upload_file(file_path, server_url)