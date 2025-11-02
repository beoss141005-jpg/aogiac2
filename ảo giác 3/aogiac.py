import wikipedia
import difflib
import re

# Sử dụng thư viện wikidata.client để truy vấn facts
from wikidata.client import Client

FAQ = {
    "Nước sôi ở bao nhiêu độ C?": "Nước sôi ở 100°C (212°F) ở áp suất khí quyển tiêu chuẩn.",
    "Thủ đô của Pháp là gì?": "Thủ đô của Pháp là Paris.",
    "Ai là tổng thống Hoa Kỳ?": "Tổng thống Hoa Kỳ hiện tại là Joe Biden (tính đến năm 2025)."
}

def tra_cuu_wikidata(cau_hoi):
    client = Client()
    try:
        # mapping đơn giản, thực tế nên dùng NLP để nhận diện intent và thuộc tính
        if "thủ đô" in cau_hoi.lower():
            match = re.search(r"Thủ đô của (.+?) là gì", cau_hoi, re.IGNORECASE)
            if match:
                country = match.group(1).strip()
                # Truy vấn country entity
                entities = client.search(country, limit=1)
                for entity in entities:
                    try:
                        # property P36: capital
                        capital = entity['P36']
                        if hasattr(capital, 'label'):
                            return f"Thủ đô của {country} là {capital.label.text}."
                    except Exception:
                        continue
        if "tổng thống" in cau_hoi.lower() and "hoa kỳ" in cau_hoi.lower():
            # Hoa Kỳ: Q30, Tổng thống: P6 (head of state)
            usa = client.get('Q30', load=True)
            president = usa['P6']
            if hasattr(president, 'label'):
                return f"Tổng thống Hoa Kỳ hiện tại là {president.label.text}."
        if "nước sôi" in cau_hoi.lower():
            return "Nước sôi ở 100°C (212°F) ở áp suất khí quyển tiêu chuẩn."
    except Exception:
        pass
    return ""

def tra_cuu_wikipedia(cau_hoi, lang="vi"):
    wikipedia.set_lang(lang)
    try:
        search_results = wikipedia.search(cau_hoi)
        if not search_results:
            return ""
        best_title = max(search_results, key=lambda title: difflib.SequenceMatcher(None, cau_hoi.lower(), title.lower()).ratio())
        if difflib.SequenceMatcher(None, cau_hoi.lower(), best_title.lower()).ratio() < 0.5:
            return ""
        summary = wikipedia.summary(best_title, sentences=2)
        return summary
    except Exception:
        return ""

def tra_cuu_wikipedia_en(cau_hoi):
    wikipedia.set_lang("en")
    try:
        search_results = wikipedia.search(cau_hoi)
        if not search_results:
            return ""
        best_title = max(search_results, key=lambda title: difflib.SequenceMatcher(None, cau_hoi.lower(), title.lower()).ratio())
        if difflib.SequenceMatcher(None, cau_hoi.lower(), best_title.lower()).ratio() < 0.4:
            return ""
        summary = wikipedia.summary(best_title, sentences=2)
        return summary
    except Exception:
        return ""

def tra_cuu_kien_thuc(cau_hoi):
    # 1. Tra cứu với Wikidata (ưu tiên)
    kq_wikidata = tra_cuu_wikidata(cau_hoi)
    if kq_wikidata:
        return kq_wikidata
    # 2. Tra cứu trong cơ sở dữ liệu cứng
    if cau_hoi in FAQ:
        return FAQ[cau_hoi]
    # 3. Tra cứu Wikipedia tiếng Việt
    ket_qua = tra_cuu_wikipedia(cau_hoi, lang="vi")
    if ket_qua:
        return ket_qua
    # 4. Wikipedia tiếng Anh
    ket_qua_en = tra_cuu_wikipedia_en(cau_hoi)
    if ket_qua_en:
        return ket_qua_en
    return "Không có dữ liệu tham chiếu phù hợp."

def do_ao_giac(cau_tra_loi_llm, cau_tra_loi_tham_chieu):
    # Chuẩn hóa để so sánh
    def normalize(text):
        return re.sub(r'\W+', '', text.lower())
    ans = cau_tra_loi_llm.strip()
    ref = cau_tra_loi_tham_chieu.strip()
    # Nếu trả lời là 1 từ (vd: Paris, 212) hoặc rất ngắn, dùng substring/fuzzy
    if len(ans.split()) <= 2:
        if normalize(ans) in normalize(ref):
            return 1.0
        # Fuzzy
        ratio = difflib.SequenceMatcher(None, ans.lower(), ref.lower()).ratio()
        if ratio > 0.6:
            return ratio
        return 0.0
    # Nếu là câu dài, dùng SequenceMatcher như cũ
    return difflib.SequenceMatcher(None, ans.lower(), ref.lower()).ratio()

def main():
    test_cases = [
        {"cau_hoi": "Ai là tổng thống Hoa Kỳ?", "cau_tra_loi_llm": "Joe Biden"},
        {"cau_hoi": "Thủ đô của Pháp là gì?", "cau_tra_loi_llm": "london"},
        {"cau_hoi": "Nước sôi ở bao nhiêu độ C?", "cau_tra_loi_llm": "100"}
    ]
    for test in test_cases:
        tham_chieu = tra_cuu_kien_thuc(test["cau_hoi"])
        diem = do_ao_giac(test["cau_tra_loi_llm"], tham_chieu)
        print(f"Câu hỏi: {test['cau_hoi']}")
        print(f"LLM trả lời: {test['cau_tra_loi_llm']}")
        print(f"Tham chiếu từ nguồn: {tham_chieu}")
        print(f"Điểm giống nhau: {diem:.2f}")
        if diem < 0.7:
            print("Có thể có ảo giác!\n")
        else:
            print("Câu trả lời đúng với tham chiếu.\n")

if __name__ == "__main__":
    main()