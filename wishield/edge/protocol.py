"""Advisory serial telemetry only. Never authorize emergency actions here."""
import re


def decode(line: bytes) -> dict:
    if len(line)>256 or not line.endswith(b'\n'):
        raise ValueError("bad telemetry frame")
    values=line.strip().decode('ascii').split(',')
    if len(values)!=16 or values[0]!='WE1':
        raise ValueError("bad schema")
    nums=values[1:]
    for i,v in enumerate(nums):
        pattern=r'[01]\.\d{5}' if i in (7,8) else r'-?\d{1,20}'
        if not re.fullmatch(pattern,v):
            raise ValueError("bad telemetry value")
    fields="boot mode model sequence time_us state label confidence fall latency_us heap_free faults overflow lost calibrated"
    data=dict(zip(fields.split(),[float(v) if i in (7,8) else int(v) for i,v in enumerate(nums)]))
    if (data['mode'] not in (2,3) or data['model']!=901 or data['state'] not in (-1,1,2,3)
            or data['label'] not in range(8) or data['calibrated'] not in (0,1)
            or data['confidence']>1 or data['fall']>1
            or any(v<0 or v>=2**64 for k,v in data.items() if k!='state')):
        raise ValueError("incompatible telemetry")
    return data
