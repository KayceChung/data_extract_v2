# Chrome Extension

Day la bo khung extension de:

- bat Authorization tu Network khi mo trang nha xe
- gui request ve API local o `http://127.0.0.1:8000`
- lay report theo ngay, co ho tro `all` o hai truong `Tu` va `Den`

## Cach dung

1. Chay Python API local:

```bash
cd scraper_nha_xe
python server.py
```

2. Mo Chrome -> `chrome://extensions`
3. Bat `Developer mode`
4. Chon `Load unpacked`
5. Tro den thu muc `chrome_extension`
6. Mo trang nha xe co request API can lay token
7. Tai lai request de extension bat `Authorization`
8. Mo popup, nhap ngay van hanh, chon `all` neu muon lay toan bo chuyen

## Ghi chu

- Neu `Authorization` khong tu dong bat, ban co the paste thu cong vao o token trong popup.
- Neu API local chay o port khac, doi truong `Backend URL` trong popup.
