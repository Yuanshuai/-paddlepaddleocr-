from pipelines.ppocr_table_rec import PPOCRTableRec
from pipelines.utils.utility import handle_html2excel





if __name__ == '__main__':

    ppocr = PPOCRTableRec("./configs/ch_ppocr_table_rec.yaml")
    result, time_dict = ppocr.predict(r"C:\Users\86195\Pictures\Screenshots\2025-05-08 182828.png")
    excel_data = handle_html2excel(result)
    result_filename = f"table/ceshi.xlsx"
    with open(result_filename, 'wb') as f:
        f.write(excel_data)
    print(f"[INFO] Result saved to {result_filename}")
    print(f"[INFO] Time cost: {time_dict}")


