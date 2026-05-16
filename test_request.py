import requests
import json

url = "http://127.0.0.1:8000/trip-summary-range"
payload_a = {
  "from_date":"2026-05-13",
  "to_date":"2026-05-15",
  "route_from":"all",
  "route_to":"all",
  "route_from_id": None,
  "route_to_id": None,
  "route_id": None,
  "auth_token":"Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ0eXAiOjEsImlkIjoxNDU3OTAsInVzciI6Imh2bWFpaG9hLmhrb3QiLCJhZ3QiOjQ2MzIxLCJjcG4iOjQ2MjQ5LCJkaWQiOjU2MDAzOCwiaXNfdnhyX2FjY291bnQiOmZhbHNlLCJwcmQiOiJibXMiLCJleHAiOjE3Nzg4NzU2NDR9.zrNT8r96eUs_XGbLbyoYwIjhS2mucmddxLPpzHqSsrI",
  "context_url":"https://nhaxe.vexere.com/api/v1/trip/get_trips?comp_id=46249&fields=Id%2CName%2CInfo%2CSeatTemplateInfo%2CFareInfo%2CStatusInfo%2CBaseId%2CType%2CTime%2CAlias%2CTeamInfo%2CVehicleInfo%2CFromArea%2CToArea%2CNote%2CRouteInfo%2CSeatSummaryInfo%2CTotalSeats%2CClosedStatus%2CPassengerMoney%2CProductMoney%2CFeeMoney%2CBranchReceiveProduct%2CRealDepartureTime%2CPickedPointsInfo%2CTransferPointsInfo%2CNewFare%2CDisplayOrder%2CDescription%2CTotalBookedSeats%2CTotalPaidSeats%2CDeposit%2CContractNumber%2CExtraNote%2CSeatTemplateName%2CTotalValidSeats%2CIsContractedBus%2CSeatTemplateId%2CPassengerProductMoney%2CPickupPassengerNumber%2CPickupPassengerMoney%2CPassengerPreOrderNumber%2CPassengerPreOrderMoney%2CUsingSpecialLayout%2CTrip_Statistic_REMOVED%2CIsEnhanced%2CVehicleId%2CFirstDriverId%2CSecondDriverId%2CThirdDriverId%2CFirstAssistantId%2CSecondAssistantId%2CThirdAssistantId%2CCode%2CDefaultTeamInfo%2CUsePhoneNumberWhenAssign%2CIsCustomerTrip%2CIsCommodityTrip%2CContractedBusMoney%2CRevenuesInfo%2CSeatPolicyInfo%2CIsPrgUpdatedDate%2CIsPrgHistoryInfo%2CBusinessType%2CDefaultTripMetadata%2CArrivalTime%2COfficialTime&date=16-05-2026&trip_id%5B%5D=21980581&trip_id%5B%5D=21981026&trip_id%5B%5D=26858352&trip_id%5B%5D=30315817&trip_id%5B%5D=33971011&trip_id%5B%5D=39060008&is_show_on_bks=1",
  "headers":{
    "Content-Type":"application/json; charset=utf-8",
    "Accept":"*/*",
    "Authorization":"Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ0eXAiOjEsImlkIjoxNDU3OTAsInVzciI6Imh2bWFpaG9hLmhrb3QiLCJhZ3QiOjQ2MzIxLCJjcG4iOjQ2MjQ5LCJkaWQiOjU2MDAzOCwiaXNfdnhyX2FjY291bnQiOmZhbHNlLCJwcmQiOiJibXMiLCJleHAiOjE3Nzg4NzU2NDR9.zrNT8r96eUs_XGbLbyoYwIjhS2mucmddxLPpzHqSsrI",
    "productname":"bms",
    "device-id":"06b17f5d199c6001dea16d66bed808eb",
    "origin-request-product":"bms",
    "origin-request-id":"46249-hvmaihoa.hkot-e88386d046579-339",
    "X-Data-Mode":"RAW",
    "X-Signature":"{\"v\":\"2\",\"t\":\"1778872106339\",\"s\":\"4d36397fd2fb4ae35aa3a52e672d101ce1e7934cd1508c858e4003990ae39f31\",\"h\":\"e88386d046579\"}",
    "X-Requested-With":"XMLHttpRequest",
    "Cookie":"ASP.NET_SessionId=w5s1kbfk12bzuaxuo2k5t010; uid=145790"
  }
}

payload_b = payload_a.copy()
payload_b.update({
    "route_from": "Hà Nội",
    "route_to": "Huế",
    "route_from_id": 178500,
    "route_to_id": 182713,
    "route_id": 26973575
})

def test(name, payload):
    print(f"--- Payload {name} ---")
    try:
        r = requests.post(url, json=payload)
        print(f"Status: {r.status_code}")
        if r.status_code == 200:
            data = r.json()
            items = data.get('trips', data.get('data', []))
            if not isinstance(items, list) and isinstance(data, list): items = data
            print(f"Count: {len(items) if isinstance(items, list) else 'N/A'}")
            if isinstance(items, list) and len(items) > 0:
                print(f"First 2: {json.dumps(items[:2], ensure_ascii=False)}")
            
            debug_keys = [k for k in data.keys() if 'debug' in k.lower() or 'metadata' in k.lower()]
            if debug_keys: print(f"Debug fields: {debug_keys}")
        else:
            print(f"Error: {r.text[:200]}")
    except Exception as e:
        print(f"Exception: {e}")

test("A", payload_a)
test("B", payload_b)
