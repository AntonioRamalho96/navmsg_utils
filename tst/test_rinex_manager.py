from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "bld"))

from nav_utils import RinexManager
import rinex_constellation_pb2
import rinex_record_pb2


def test_rinex_manager_loads_records():
    rinex_path = Path(__file__).resolve().parent / "test_files" / "rinex_4.rnx"
    manager = RinexManager()
    manager.load(str(rinex_path))

    records = manager.get_serialized_rinex_records()
    assert len(records) == 3

    first = rinex_record_pb2.RinexNavRecord()
    first.ParseFromString(records[0])
    first.constellation == rinex_constellation_pb2.GPS
    assert first.svid == 1

    second = rinex_record_pb2.RinexNavRecord()
    second.ParseFromString(records[1])
    second.constellation == rinex_constellation_pb2.GALILEO
    assert second.svid == 12


def test_rinex_manager_loads_rinex3_records():
    rinex_path = Path(__file__).resolve().parent / "test_files" / "rinex_3.rnx"
    manager = RinexManager()
    manager.load(str(rinex_path))

    records = manager.get_serialized_rinex_records()
    assert len(records) == 6

    parsed_records = []
    for serialized_record in records:
        record = rinex_record_pb2.RinexNavRecord()
        record.ParseFromString(serialized_record)
        parsed_records.append(record)

    assert [record.svid for record in parsed_records] == [1, 1, 10, 10, 2, 6]

    first = parsed_records[0]
    assert first.constellation == rinex_constellation_pb2.GPS
    assert first.navmsg_type == rinex_record_pb2.GPS_LNAV
    assert first.svid == 1
    assert first.year == 2026
    assert first.month == 1
    assert first.day == 1
    assert first.hour == 0
    assert first.iode == 9
    assert first.sv_clock_bias == 3.478410653770e-04

    fourth = parsed_records[3]
    assert fourth.constellation == rinex_constellation_pb2.GPS
    assert fourth.navmsg_type == rinex_record_pb2.GPS_LNAV
    assert fourth.svid == 10
    assert fourth.hour == 4
    assert fourth.iode == 42

    galileo_inav = parsed_records[4]
    assert galileo_inav.constellation == rinex_constellation_pb2.GALILEO
    assert galileo_inav.navmsg_type == rinex_record_pb2.GALILEO_INAV
    assert galileo_inav.svid == 2
    assert galileo_inav.iode == 68
    assert galileo_inav.galileo.data_source == rinex_record_pb2.INAV_MERGED
    assert galileo_inav.galileo.gal_week == 2399
    assert galileo_inav.t_tm == 346255

    second_galileo_inav = parsed_records[5]
    assert second_galileo_inav.constellation == rinex_constellation_pb2.GALILEO
    assert second_galileo_inav.navmsg_type == rinex_record_pb2.GALILEO_INAV
    assert second_galileo_inav.svid == 6
    assert second_galileo_inav.galileo.data_source == rinex_record_pb2.INAV_MERGED
    assert second_galileo_inav.galileo.gal_week == 2399
    assert second_galileo_inav.t_tm == 346264


if __name__ == "__main__":
    test_rinex_manager_loads_records()
    test_rinex_manager_loads_rinex3_records()