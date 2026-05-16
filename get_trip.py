import json
import os

import requests


URL = "https://nhaxe.vexere.com/api/v1/trip/get_trips?comp_id=46249&fields=Id%2CName%2CInfo%2CSeatTemplateInfo%2CFareInfo%2CStatusInfo%2CBaseId%2CType%2CTime%2CAlias%2CTeamInfo%2CVehicleInfo%2CFromArea%2CToArea%2CNote%2CRouteInfo%2CSeatSummaryInfo%2CTotalSeats%2CClosedStatus%2CPassengerMoney%2CProductMoney%2CFeeMoney%2CBranchReceiveProduct%2CRealDepartureTime%2CPickedPointsInfo%2CTransferPointsInfo%2CNewFare%2CDisplayOrder%2CDescription%2CTotalBookedSeats%2CTotalPaidSeats%2CDeposit%2CContractNumber%2CExtraNote%2CSeatTemplateName%2CTotalValidSeats%2CIsContractedBus%2CSeatTemplateId%2CPassengerProductMoney%2CPickupPassengerNumber%2CPickupPassengerMoney%2CPassengerPreOrderNumber%2CPassengerPreOrderMoney%2CUsingSpecialLayout%2CTrip_Statistic_REMOVED%2CIsEnhanced%2CVehicleId%2CFirstDriverId%2CSecondDriverId%2CThirdDriverId%2CFirstAssistantId%2CSecondAssistantId%2CThirdAssistantId%2CCode%2CDefaultTeamInfo%2CUsePhoneNumberWhenAssign%2CIsCustomerTrip%2CIsCommodityTrip%2CContractedBusMoney%2CRevenuesInfo%2CSeatPolicyInfo%2CIsPrgUpdatedDate%2CIsPrgHistoryInfo%2CBusinessType%2CDefaultTripMetadata%2CArrivalTime%2COfficialTime&date=14-05-2026&trip_id%5B%5D=21980581&trip_id%5B%5D=21981026&trip_id%5B%5D=26858352&trip_id%5B%5D=30315817&trip_id%5B%5D=33971011&trip_id%5B%5D=39060008&is_show_on_bks=1"
OUT_OK = "get_trips.json"
OUT_ERR = "get_trips_error.json"


def main() -> int:
    token = os.getenv(
        "VEXERE_AUTH_TOKEN",
        "Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ0eXAiOjEsImlkIjoxNDU3OTAsInVzciI6Imh2bWFpaG9hLmhrb3QiLCJhZ3QiOjQ2MzIxLCJjcG4iOjQ2MjQ5LCJpc192eHJfYWNjb3VudCI6ZmFsc2UsInByZCI6bnVsbCwiZXhwIjoxNzc4ODMzODIzfQ.OEl8NeIAn3Eu8InxjbBRFxNogVzqDV2eTi-OszdwsFg",
    ).strip()

    headers = {
        "Authorization": token,
        "Accept": "*/*",
        "Accept-Language": "vi,en;q=0.9,en-US;q=0.8",
        "Content-Type": "application/json; charset=utf-8",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
        "Referer": "https://nhaxe.vexere.com/",
        "Origin": "https://nhaxe.vexere.com",
        "X-Requested-With": "XMLHttpRequest",
        "X-Data-Mode": "RAW",
        "Origin-Request-Product": "bms",
        "Productname": "bms",
    }

    # Mot so endpoint yeu cau cookie phien dang nhap web. Co the set tu env: VEXERE_COOKIE
    # Vi du PowerShell: $env:VEXERE_COOKIE = "key1=value1; key2=value2"
    cookie = os.getenv("VEXERE_COOKIE", "").strip()
    if cookie:
        headers["Cookie"] = cookie

    # Cac header duoi day thuong phai copy truc tiep tu request get_trips thanh cong trong Network.
    # Neu sai/le timestamp se bi Unauthorized.
    device_id = os.getenv("VEXERE_DEVICE_ID", "").strip()
    if device_id:
        headers["Device-Id"] = device_id

    origin_request_id = os.getenv("VEXERE_ORIGIN_REQUEST_ID", "").strip()
    if origin_request_id:
        headers["Origin-Request-Id"] = origin_request_id

    signature = os.getenv("VEXERE_X_SIGNATURE", "").strip()
    if signature:
        headers["X-Signature"] = signature

    response = requests.get(URL, headers=headers, timeout=30)

    if response.status_code == 200:
        with open(OUT_OK, "w", encoding="utf-8") as f:
            json.dump(response.json(), f, ensure_ascii=False, indent=2)
        print(f"Da luu ket qua vao {OUT_OK}")
        return 0

    error_payload = {
        "status_code": response.status_code,
        "reason": response.reason,
        "url": response.url,
        "response_headers": dict(response.headers),
        "body_text": response.text,
    }
    with open(OUT_ERR, "w", encoding="utf-8") as f:
        json.dump(error_payload, f, ensure_ascii=False, indent=2)

    print(f"API loi {response.status_code} {response.reason}")
    print(f"Da luu chi tiet loi vao {OUT_ERR}")
    if response.status_code in (400, 401, 403):
        print("Khong du quyen voi bo header hien tai.")
        print("Can copy moi: Authorization + Cookie + Device-Id + Origin-Request-Id + X-Signature tu request get_trips thanh cong trong Network.")
        print("Luu y: X-Signature co timestamp, de lau se het hieu luc.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())