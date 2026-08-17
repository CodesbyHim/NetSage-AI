from src.rule_checker import (
    check_duplicate_ips,
    check_wrong_masks,
    check_gateway_mismatch,
    check_interface_down,
    check_missing_vlan,
    check_missing_route,
)


def test_duplicate_ip_detection():
    config = """
    interface GigabitEthernet0/0
     ip address 192.168.10.1 255.255.255.0

    interface GigabitEthernet0/1
     ip address 192.168.10.1 255.255.255.0
    """

    findings = check_duplicate_ips(config)

    assert any(
        finding["check"] == "duplicate_ip"
        for finding in findings
    )


def test_wrong_mask_detection():
    config = """
    interface GigabitEthernet0/0
     ip address 192.168.10.1 255.255.0.255
    """

    findings = check_wrong_masks(config)

    assert any(
        finding["check"] == "wrong_mask"
        for finding in findings
    )


def test_gateway_mismatch_detection():
    findings = check_gateway_mismatch(
        host_ip="192.168.10.10",
        subnet_mask="255.255.255.0",
        gateway="192.168.20.1",
    )

    assert any(
        finding["check"] == "gateway_mismatch"
        for finding in findings
    )


def test_interface_down_detection():
    config = """
    Interface              IP-Address      OK? Method Status                Protocol
    GigabitEthernet0/0     192.168.10.1   YES manual up                    up
    GigabitEthernet0/1     unassigned      YES unset  administratively down down
    """

    findings = check_interface_down(config)

    assert any(
        finding["check"] == "interface_down"
        for finding in findings
    )


def test_missing_vlan_detection():
    show_vlan = """
    VLAN Name                             Status    Ports
    ---- -------------------------------- --------- -------------------------------
    1    default                          active    Fa0/1
    10   Users                            active    Fa0/2
    """

    findings = check_missing_vlan(
        vlan_id=20,
        show_vlan_output=show_vlan,
    )

    assert any(
        finding["check"] == "missing_vlan"
        for finding in findings
    )


def test_missing_route_detection():
    show_routes = """
    C    192.168.10.0/24 is directly connected, GigabitEthernet0/0
    """

    findings = check_missing_route(
        destination="192.168.20.0/24",
        show_ip_route_output=show_routes,
    )

    assert any(
        finding["check"] == "missing_route"
        for finding in findings
    )