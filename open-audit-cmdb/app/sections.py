"""Device detail section definitions.

Section names, grouping and column order follow the Open-AudIT 6.0.4 standard
device page (Summary / Hardware / Software / Settings accordion), so the CMDB
shows the same information in the same place.

Two section kinds exist:

* ``form``  - read-only label/value fields laid out in three columns.
* ``table`` - one row per component record (``current = 'y'``).
"""

from __future__ import annotations

import ipaddress
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any, Callable

# ---------------------------------------------------------------------------
# Value formatters
# ---------------------------------------------------------------------------

_EMPTY_DATES = {"2000-01-01 00:00:00", "0000-00-00 00:00:00", "2000-01-01", "0000-00-00"}


def text(value: Any) -> str:
    """Render a value as text; Open-AudIT's placeholder dates become blank."""
    if value is None:
        return ""
    if isinstance(value, datetime):
        value = value.strftime("%Y-%m-%d %H:%M:%S")
    elif isinstance(value, date):
        value = value.strftime("%Y-%m-%d")
    elif isinstance(value, bytes):
        value = value.decode("utf-8", "replace")
    value = str(value)
    return "" if value in _EMPTY_DATES else value


def ip(value: Any) -> str:
    """Open-AudIT stores IPv4 zero padded (192.168.001.010)."""
    raw = text(value)
    if raw.count(".") == 3 and ":" not in raw:
        try:
            return str(ipaddress.IPv4Address(".".join(str(int(p)) for p in raw.split("."))))
        except ValueError:
            return raw
    return raw


def _number(value: Any) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def disk_size(value: Any) -> str:  # stored in MB
    n = _number(value)
    return f"{n / 1024:,.0f} GB" if n is not None else ""


def partition_size(value: Any) -> str:  # stored in MB, shown in GB (/1000 like Open-AudIT)
    n = _number(value)
    return f"{n / 1000:,.0f} GB" if n is not None else ""


def memory_size(value: Any) -> str:  # stored in MB
    n = _number(value)
    if n is None:
        return ""
    return f"{n / 1024:,.0f} GB" if n >= 1024 else f"{n:,.0f} MB"


def device_memory(value: Any) -> str:  # devices.memory_count is stored in KB
    n = _number(value)
    if not n:
        return ""
    return f"{n / 1024 / 1024:g} GB"


def mhz(value: Any) -> str:
    n = _number(value)
    return f"{n:,.0f} MHz" if n else ""


def bytes_size(value: Any) -> str:
    n = _number(value)
    if n is None:
        return ""
    if n >= 1024 * 1024:
        return f"{int(n / 1024 / 1024):,} MB"
    return f"{int(n / 1024):,} KB"


def net_speed(value: Any) -> str:  # bits per second
    n = _number(value)
    if not n:
        return ""
    if n < 1000:
        return f"{n:,.0f} b/s"
    if n <= 1_000_000:
        return f"{n / 1000:,.0f} Kb/s"
    if n < 1_000_000_000:
        return f"{n / 1_000_000:,.0f} Mb/s"
    return f"{n / 1_000_000_000:,.0f} Gb/s"


# ---------------------------------------------------------------------------
# Section model
# ---------------------------------------------------------------------------

Formatter = Callable[[Any], str]


@dataclass(frozen=True)
class Col:
    label: str
    key: str
    fmt: Formatter = text
    # For form sections: where the value comes from.
    # "device" = devices row, "first" = first row of the section's table,
    # "extra" = values computed in db.get_device_detail (location, rack, ...).
    source: str = "device"
    # Optional: device list filter applied by the "view similar" link button.
    link: str | None = None
    # Optional: the ``devices`` column edited through this field when it is not ``key``
    # (e.g. "Organisation" shows org_name but edits org_id). See EDITABLE_COLUMNS.
    edit: str | None = None

    @property
    def edit_column(self) -> str | None:
        if self.edit:
            return self.edit
        if self.source == "device" and self.key in EDITABLE_COLUMNS:
            return self.key
        return None


@dataclass(frozen=True)
class Section:
    key: str
    title: str
    group: str  # summary | hardware | software | settings
    kind: str  # form | table
    table: str | None = None
    columns: tuple = ()  # table: tuple[Col]; form: tuple[tuple[Col, ...], ...] (3 columns)
    icon: str | None = None  # Open-AudIT icon name (defaults to key)
    order: tuple[str, ...] = field(default_factory=tuple)


# ---------------------------------------------------------------------------
# Editable device attributes
# ---------------------------------------------------------------------------
# The ``devices`` columns that Open-AudIT 6.0.4's device page lets a user edit
# (read_field/read_select with $update in devicesRead.php, Community edition).
# kind: text | date | int | ip | select. options (select only): "attr:<type>"
# (attributes table), "orgs", "locations" or "yn". bulk=False for values that are
# unique per device, so the bulk editor does not offer them.

@dataclass(frozen=True)
class EditSpec:
    kind: str = "text"
    options: str | None = None
    bulk: bool = True
    required: bool = False


_UNIQUE = EditSpec(bulk=False)
_DATE = EditSpec("date")

EDITABLE_COLUMNS: dict[str, EditSpec] = {
    # Summary
    "name": EditSpec(bulk=False, required=True),
    "org_id": EditSpec("select", "orgs"),
    "manufacturer": EditSpec(),
    "os_group": EditSpec(),
    "ip": EditSpec("ip", bulk=False),
    "status": EditSpec("select", "attr:status"),
    "model": EditSpec(),
    "os_name": EditSpec(),
    "type": EditSpec("select", "attr:type"),
    "environment": EditSpec("select", "attr:environment"),
    "serial": _UNIQUE,
    "description": EditSpec(),
    # Details
    "hostname": _UNIQUE,
    "dns_hostname": _UNIQUE,
    "form_factor": EditSpec(),
    "os_family": EditSpec(),
    "domain": EditSpec(),
    "dns_domain": EditSpec(),
    "class": EditSpec("select", "attr:class"),
    "os_installation_date": _DATE,
    "fqdn": _UNIQUE,
    "dns_fqdn": _UNIQUE,
    "function": EditSpec(),
    # Cellular Details
    "service_number": _UNIQUE,
    "service_network": EditSpec(),
    "serial_imei": _UNIQUE,
    "service_type": EditSpec(),
    "service_provider": EditSpec(),
    "serial_sim": _UNIQUE,
    "service_plan": EditSpec(),
    "unlock_pin": _UNIQUE,
    # FirstWave (Open-AudIT fills the group/role/... lists from NMIS integrations;
    # without one they are free text here)
    "nmis_manage": EditSpec("select", "yn"),
    "nmis_name": _UNIQUE,
    "nmis_notes": EditSpec(),
    "omk_uuid": _UNIQUE,
    "nmis_group": EditSpec(),
    "nmis_role": EditSpec(),
    "nmis_business_service": EditSpec(),
    "nmis_customer": EditSpec(),
    "nmis_poller_uuid": EditSpec(),
    # Location
    "location_id": EditSpec("select", "locations"),
    "owner": EditSpec(),
    "switch_device_id": EditSpec("int"),
    "switch_port": EditSpec("int", bulk=False),
    "patch_panel": EditSpec(),
    "patch_panel_port": EditSpec("int", bulk=False),
    # Purchase
    "purchase_invoice": EditSpec(),
    "purchase_order_number": EditSpec(),
    "purchase_cost_center": EditSpec(),
    "purchase_vendor": EditSpec(),
    "purchase_amount": EditSpec(),
    "purchase_date": _DATE,
    "purchase_service_contract_number": EditSpec(),
    "asset_number": _UNIQUE,
    "asset_tag": _UNIQUE,
    "lease_expiry_date": _DATE,
    "end_of_production": _DATE,
    "end_of_service": _DATE,
    "end_of_life": _DATE,
    "warranty_duration": EditSpec("int"),
    "warranty_expires": _DATE,
    "warranty_status": EditSpec(),
    "maintenance_expires": _DATE,
}


def _form(*columns: tuple[Col, ...]) -> tuple:
    return tuple(columns)


GROUPS = (
    ("summary", "Summary"),
    ("hardware", "Hardware"),
    ("software", "Software"),
    ("settings", "Settings"),
)

SECTIONS: tuple[Section, ...] = (
    # ---------------------------------------------------------------- Summary
    Section(
        "summary", "Summary", "summary", "form",
        columns=_form(
            (Col("Name", "name"), Col("Organisation", "org_name", edit="org_id"),
             Col("Manufacturer", "manufacturer", link="manufacturer"),
             Col("OS Group", "os_group", link="os_group")),
            (Col("IP", "ip", ip), Col("Status", "status"),
             Col("Model", "model", link="model"), Col("OS Name", "os_name")),
            (Col("Type", "type", link="type"), Col("Environment", "environment"),
             Col("Serial", "serial"), Col("Description", "description")),
        ),
    ),
    Section(
        "details", "Details", "summary", "form",
        columns=_form(
            (Col("Hostname", "hostname"), Col("DNS Hostname", "dns_hostname"),
             Col("Form Factor", "form_factor"), Col("OS Family", "os_family", link="os_family"),
             Col("Processors", "processor_count"), Col("Uptime", "uptime"),
             Col("VM Host", "vm_server_name"), Col("OS CPE", "os_cpe")),
            (Col("Domain", "domain"), Col("DNS Domain", "dns_domain"), Col("Class", "class"),
             Col("OS Version", "os_version"), Col("Memory", "memory_count", device_memory),
             Col("OS Installation Date", "os_installation_date"), Col("Service Tag", "service_tag")),
            (Col("FQDN", "fqdn"), Col("DNS FQDN", "dns_fqdn"), Col("Function", "function"),
             Col("UUID", "uuid"), Col("First Seen", "first_seen"), Col("Last Seen", "last_seen"),
             Col("Last Seen By", "last_seen_by")),
        ),
    ),
    Section(
        "applications", "Applications", "summary", "table", table="application",
        columns=(Col("Name", "applications.name"), Col("Description", "applications.description")),
    ),
    Section(
        "attachments", "Attachments", "summary", "table", table="attachment",
        columns=(Col("Name", "name"), Col("Filename", "filename"),
                 Col("Edited By", "edited_by"), Col("Edited Date", "edited_date")),
    ),
    Section(
        "audit_log", "Audit Log", "summary", "table", table="audit_log",
        columns=(Col("On", "timestamp"), Col("By", "username"), Col("Type", "type"),
                 Col("Submitted From", "ip", ip), Col("Version", "version")),
        order=("timestamp DESC",),
    ),
    Section(
        "cell_details", "Cellular Details", "summary", "form",
        columns=_form(
            (Col("Service Number", "service_number"), Col("Service Network", "service_network"),
             Col("Serial IMEI", "serial_imei")),
            (Col("Service Type", "service_type"), Col("Service Provider", "service_provider"),
             Col("Serial SIM", "serial_sim")),
            (Col("Service Plan", "service_plan"), Col("Unlock PIN", "unlock_pin")),
        ),
    ),
    Section(
        "change_log", "Change Log", "summary", "table", table="change_log",
        columns=(Col("ID", "id"), Col("Timestamp", "timestamp"), Col("Table", "db_table"),
                 Col("Action", "db_action"), Col("Details", "details")),
        order=("timestamp DESC",),
    ),
    Section(
        "cloud", "Cloud Details", "summary", "form",
        columns=_form(
            (Col("Instance Provider", "instance_provider"), Col("Instance Ident", "instance_ident"),
             Col("Instance State", "instance_state"), Col("Instance Type", "instance_type")),
            (), (),
        ),
    ),
    Section(
        "cluster", "Cluster", "summary", "table", table="cluster",
        columns=(Col("Name", "clusters.name"), Col("Purpose", "clusters.purpose"),
                 Col("Role", "role")),
    ),
    Section(
        "credentials", "Credentials", "summary", "table", table="credential",
        columns=(Col("Name", "name"), Col("Type", "type"), Col("Description", "description")),
    ),
    Section(
        "discovery_log", "Discovery Log", "summary", "table", table="discovery_log",
        columns=(Col("ID", "id"), Col("Discovery Name", "discoveries.name"),
                 Col("Timestamp", "timestamp"), Col("Status", "command_status"),
                 Col("Message", "message")),
        order=("timestamp DESC",),
    ),
    Section(
        "edit_log", "Edit Log", "summary", "table", table="edit_log",
        columns=(Col("On", "timestamp"), Col("By", "source"), Col("Attribute", "db_column"),
                 Col("Previous Value", "previous_value"), Col("Value", "value")),
        order=("timestamp DESC",),
    ),
    Section("fields", "Fields", "summary", "form"),  # rendered from custom fields
    Section(
        "firstwave", "FirstWave", "summary", "form", icon="opmantek_details",
        columns=_form(
            (Col("NMIS Manage", "nmis_manage"), Col("NMIS Name", "nmis_name"),
             Col("NMIS Notes", "nmis_notes"), Col("OMK UUID", "omk_uuid")),
            (Col("NMIS Group", "nmis_group"), Col("NMIS Role", "nmis_role")),
            (Col("NMIS Business Service", "nmis_business_service"),
             Col("NMIS Customer", "nmis_customer"), Col("NMIS Poller", "nmis_poller_uuid")),
        ),
    ),
    Section(
        "images", "Images", "summary", "table", table="image",
        columns=(Col("Name", "name"), Col("Filename", "filename"),
                 Col("Edited By", "edited_by"), Col("Edited Date", "edited_date")),
    ),
    Section(
        "ip", "IP Addresses", "summary", "table", table="ip",
        columns=(Col("Interface", "interface"), Col("Index", "net_index"), Col("IP", "ip", ip),
                 Col("Mac", "mac"), Col("Netmask", "netmask", ip), Col("CIDR", "cidr"),
                 Col("Version", "version")),
    ),
    Section(
        "location", "Location", "summary", "form",
        columns=_form(
            (Col("Location", "location_name", source="extra", edit="location_id"),
             Col("Address", "location_address", source="extra"),
             Col("City", "location_city", source="extra"),
             Col("State", "location_state", source="extra"),
             Col("Country", "location_country", source="extra")),
            (Col("Owner", "owner"), Col("Organisation", "org_name"),
             Col("Rack", "rack_name", source="extra"),
             Col("Position in Rack", "rack_position", source="extra"),
             Col("Rack Location", "rack_location", source="extra")),
            (Col("Switch Device ID", "switch_device_id"), Col("Switch Port", "switch_port"),
             Col("Patch Panel", "patch_panel"), Col("Patch Panel Port", "patch_panel_port")),
        ),
    ),
    Section(
        "purchase", "Purchase", "summary", "form",
        columns=_form(
            (Col("Purchase Invoice", "purchase_invoice"),
             Col("Purchase Order Number", "purchase_order_number"),
             Col("Purchase Cost Center", "purchase_cost_center"),
             Col("Purchase Vendor", "purchase_vendor"), Col("Purchase Amount", "purchase_amount"),
             Col("Purchase Date", "purchase_date"),
             Col("Purchase Service Contract Number", "purchase_service_contract_number")),
            (Col("Asset Number", "asset_number"), Col("Asset Tag", "asset_tag"),
             Col("Lease Expiry Date", "lease_expiry_date"),
             Col("End Of Production", "end_of_production"),
             Col("End Of Service", "end_of_service"), Col("End Of Life", "end_of_life")),
            (Col("Warranty Duration", "warranty_duration"),
             Col("Warranty Expires", "warranty_expires"),
             Col("Warranty Status", "warranty_status"),
             Col("Maintenance Expires", "maintenance_expires")),
        ),
    ),
    Section(
        "snmp", "SNMP Details", "summary", "form", icon="snmp_details",
        columns=_form(
            (Col("SysName", "sysName"), Col("SNMP Version", "snmp_version"),
             Col("SNMP OID", "snmp_oid")),
            (Col("SysDescr", "sysDescr"), Col("SysContact", "sysContact")),
            (Col("SysLocation", "sysLocation"), Col("SysUptime", "sysUpTime")),
        ),
    ),
    Section(
        "windows", "Windows", "summary", "form", table="windows",
        columns=_form(
            tuple(Col(label, key, source="first") for label, key in (
                ("Registered User", "registered_user"), ("Organisation", "organisation"),
                ("Language", "language"), ("Time Caption", "time_caption"),
                ("Time Daylight", "time_daylight"), ("Install Directory", "install_directory"))),
            tuple(Col(label, key, source="first") for label, key in (
                ("Boot Device", "boot_device"), ("User Name", "user_name"),
                ("Service Pack", "service_pack"), ("Build Number", "build_number"),
                ("Part Of Domain", "part_of_domain"), ("Workgroup", "workgroup"))),
            tuple(Col(label, key, source="first") for label, key in (
                ("Domain Role", "domain_role"), ("Domain Short", "domain_short"),
                ("Active Directory OU", "active_directory_ou"),
                ("Domain Controller Address", "domain_controller_address"),
                ("Domain Controller Name", "domain_controller_name"))),
        ),
    ),
    # --------------------------------------------------------------- Hardware
    Section(
        "access_point", "Access Point", "hardware", "table", table="access_point",
        columns=(Col("Name", "name"), Col("Model", "model"), Col("Serial", "serial"),
                 Col("Ethernet MAC", "ethernet_mac"), Col("Radio MAC", "mac"), Col("IP", "ip", ip),
                 Col("Location", "location"), Col("Status", "status"),
                 Col("IOS Version", "ios_version"), Col("Software Version", "software_version")),
    ),
    Section(
        "bios", "Bios", "hardware", "form", table="bios",
        columns=_form(
            (Col("Manufacturer", "manufacturer", source="first"),
             Col("Model", "model", source="first")),
            (Col("Serial", "serial", source="first"),
             Col("SM Version", "smversion", source="first")),
            (Col("Version", "version", source="first"),
             Col("Asset Tag", "asset_tag", source="first")),
        ),
    ),
    Section(
        "disk", "Disk", "hardware", "table", table="disk",
        columns=(Col("Index", "hard_drive_index"), Col("Manufacturer", "manufacturer"),
                 Col("Model", "model"), Col("Family", "model_family"), Col("Caption", "caption"),
                 Col("Serial", "serial"), Col("Size", "size", disk_size),
                 Col("Smart Status", "status"), Col("Interface", "interface_type"),
                 Col("Firmware", "firmware")),
    ),
    Section(
        "memory", "Memory", "hardware", "table", table="memory",
        columns=(Col("Bank", "bank"), Col("Type", "type"), Col("Form Factor", "form_factor"),
                 Col("Detail", "detail"), Col("Serial", "serial"),
                 Col("Capacity", "size", memory_size), Col("Speed", "speed", mhz)),
    ),
    Section(
        "module", "Module", "hardware", "table", table="module",
        columns=(Col("Index", "module_index"), Col("Connected To", "contained_in"),
                 Col("Class", "class_text"), Col("Description", "description"),
                 Col("HW Revision", "hardware_revision"), Col("FW Revision", "firmware_revision"),
                 Col("SW Revision", "software_revision"), Col("Serial", "serial"),
                 Col("Asset ID", "asset_ident"), Col("Is FRU", "is_fru")),
    ),
    Section(
        "monitor", "Monitor", "hardware", "table", table="monitor",
        columns=(Col("Model", "model"), Col("Manufacturer", "manufacturer"), Col("Serial", "serial"),
                 Col("Manufacture Date", "manufacture_date"), Col("Size", "size"),
                 Col("Description", "description"), Col("Aspect Ratio", "aspect_ratio")),
    ),
    Section(
        "motherboard", "Motherboard", "hardware", "form", table="motherboard",
        columns=_form(
            (Col("Manufacturer", "manufacturer", source="first"),
             Col("Model", "model", source="first")),
            (Col("Serial", "serial", source="first"),
             Col("Memory Slot Count", "memory_slot_count", source="first")),
            (Col("Processor Slot Count", "processor_slot_count", source="first"),
             Col("Processor Type", "processor_type", source="first")),
        ),
    ),
    Section(
        "network", "Network", "hardware", "table", table="network",
        columns=(Col("Connection", "connection"), Col("MAC Address", "mac"), Col("Model", "model"),
                 Col("Manufacturer", "manufacturer"), Col("Speed", "speed", net_speed),
                 Col("Status", "connection_status"), Col("Type", "type"),
                 Col("DHCP", "dhcp_enabled"), Col("VLAN", "vlan"), Col("VLAN ID", "vlan_id")),
    ),
    Section(
        "optical", "Optical", "hardware", "table", table="optical",
        columns=(Col("Description", "description"), Col("Model", "model"),
                 Col("Mount Point", "mount_point"), Col("Device", "device")),
    ),
    Section(
        "partition", "Partition", "hardware", "table", table="partition",
        columns=(Col("Disk", "hard_drive_index"), Col("Index", "partition_disk_index"),
                 Col("Type", "type"), Col("Mount Point", "mount_point"),
                 Col("Size", "size", partition_size), Col("Free", "free", partition_size),
                 Col("Used", "used", partition_size), Col("Format", "format"),
                 Col("Serial", "serial"), Col("Encryption Status", "encryption_status"),
                 Col("Encryption Method", "encryption_method")),
    ),
    Section(
        "processor", "Processor", "hardware", "form", table="processor",
        columns=_form(
            (Col("Manufacturer", "manufacturer", source="first"),
             Col("Description", "description", source="first"),
             Col("Speed", "speed", mhz, source="first")),
            (Col("Architecture", "architecture", source="first"),
             Col("Socket", "socket", source="first"),
             Col("Hyperthreading", "hyperthreading", source="first")),
            (Col("Physical Count", "physical_count", source="first"),
             Col("Core Count", "core_count", source="first"),
             Col("Logical Count", "logical_count", source="first")),
        ),
    ),
    Section(
        "radio", "Radio", "hardware", "table", table="radio",
        columns=(Col("Index", "net_index"), Col("RX Level", "rx_level"),
                 Col("RX Profile", "rx_profile"), Col("RX Freq", "rx_freq"),
                 Col("RX Power", "rx_power"), Col("RX Bitrate", "rx_bitrate"),
                 Col("TX Level", "tx_level"), Col("TX Profile", "tx_profile"),
                 Col("TX Freq", "tx_freq"), Col("TX Power", "tx_power"),
                 Col("TX Bitrate", "tx_bitrate")),
    ),
    Section(
        "san", "SAN", "hardware", "table", table="san",
        columns=(Col("Type", "type"), Col("Manufacturer", "manufacturer"), Col("Serial", "serial"),
                 Col("Part Number", "part_number"), Col("Location", "location"),
                 Col("Attached To", "attached_to"), Col("Status", "status")),
    ),
    Section(
        "scsi", "SCSI", "hardware", "table", table="scsi",
        columns=(Col("Name", "name"), Col("Manufacturer", "manufacturer"), Col("Type", "type"),
                 Col("Device", "device")),
    ),
    Section(
        "sound", "Sound", "hardware", "table", table="sound",
        columns=(Col("Name", "name"), Col("Manufacturer", "manufacturer"), Col("Device", "device")),
    ),
    Section(
        "usb", "USB", "hardware", "table", table="usb",
        columns=(Col("Name", "name"), Col("Manufacturer", "manufacturer"), Col("Class", "class"),
                 Col("Description", "description"), Col("Present", "present"),
                 Col("Status", "status"), Col("Availability", "availability"),
                 Col("Error Code", "config_manager_error_code")),
    ),
    Section(
        "video", "Video", "hardware", "table", table="video",
        columns=(Col("Model", "model"), Col("Manufacturer", "manufacturer"),
                 Col("Memory", "size"), Col("Device", "device")),
    ),
    # --------------------------------------------------------------- Software
    Section(
        "antivirus", "Antivirus", "software", "table", table="antivirus",
        columns=(Col("Name", "name"), Col("Status", "status"), Col("State", "state"),
                 Col("Executable", "executable"), Col("Reportable", "reportable")),
    ),
    Section(
        "firewall", "Firewall", "software", "table", table="firewall",
        columns=(Col("Name", "name"), Col("Status", "status"), Col("State", "state"),
                 Col("Executable", "executable"), Col("Reportable", "reportable")),
    ),
    Section(
        "firewall_rule", "Firewall Rule", "software", "table", table="firewall_rule",
        columns=(Col("Name", "name"), Col("Profile", "profile"), Col("Enabled", "enabled"),
                 Col("Direction", "direction"), Col("Action", "action"),
                 Col("Local Port", "local_port"), Col("Remote Port", "remote_port")),
    ),
    Section(
        "license", "License", "software", "table", table="license",
        columns=(Col("Name", "name"), Col("Software Name", "software_name"),
                 Col("Software Version", "software_version"),
                 Col("Purchase Count", "purchase_count"), Col("Used Count", "used_count"),
                 Col("Expiry Date", "expiry_date")),
    ),
    Section(
        "server", "Server", "software", "table", table="server",
        columns=(Col("Type", "type"), Col("Name", "name"), Col("Full Name", "full_name"),
                 Col("Version", "version"), Col("Status", "status"), Col("IP", "ip", ip),
                 Col("Port", "port")),
    ),
    Section(
        "service", "Service", "software", "table", table="service",
        columns=(Col("Name", "name"), Col("Description", "description"),
                 Col("Start Mode", "start_mode"), Col("User", "user"), Col("State", "state")),
    ),
    Section(
        "software", "Software", "software", "table", table="software",
        columns=(Col("Name", "name"), Col("Version", "version"), Col("Publisher", "publisher"),
                 Col("Type", "type"), Col("Installed On", "installed_on"),
                 Col("Installed By", "installed_by")),
    ),
    Section(
        "software_key", "Software Key", "software", "table", table="software_key",
        columns=(Col("Name", "name"), Col("Text", "string"), Col("Edition", "edition"),
                 Col("Release", "rel")),
    ),
    # --------------------------------------------------------------- Settings
    Section(
        "arp", "ARP", "settings", "table", table="arp",
        columns=(Col("IP", "ip", ip), Col("Mac", "mac"), Col("Interface", "interface"),
                 Col("Interface ID", "interface_id"), Col("MAC Manufacturer", "manufacturer"),
                 Col("VLAN", "vlan"), Col("VLAN ID", "vlan_id")),
    ),
    Section(
        "certificate", "Certificate", "settings", "table", table="certificate",
        columns=(Col("Common Name", "common_name"), Col("Issuer Name", "issuer_name"),
                 Col("Valid From", "valid_from"), Col("Valid To", "valid_to"),
                 Col("File", "name")),
    ),
    Section(
        "cli_config", "CLI Config", "settings", "table", table="cli_config",
        columns=(Col("Name", "name"), Col("Last Seen", "last_seen"), Col("Config", "config")),
    ),
    Section(
        "dns", "DNS", "settings", "table", table="dns",
        columns=(Col("Name", "name"), Col("FQDN", "fqdn"), Col("IP", "ip", ip)),
    ),
    Section(
        "file", "File", "settings", "table", table="file",
        columns=(Col("Name", "name"), Col("Directory", "directory"), Col("Full Name", "full_name"),
                 Col("Size", "size"), Col("Last Changed", "last_changed"), Col("Owner", "owner"),
                 Col("Permission", "permission")),
    ),
    Section(
        "executable", "Executable", "settings", "table", table="executable",
        columns=(Col("Name", "name"), Col("Full Name", "full_name"),
                 Col("Description", "description"), Col("Size", "size", bytes_size),
                 Col("Last Changed", "last_changed"), Col("Owner", "owner"),
                 Col("Permission", "permission")),
    ),
    Section(
        "log", "Log", "settings", "table", table="log",
        columns=(Col("Name", "name"), Col("File Name", "file_name"), Col("Size", "file_size"),
                 Col("Max Size", "max_file_size"), Col("Overwrite", "overwrite")),
    ),
    Section(
        "netstat", "Netstat", "settings", "table", table="netstat",
        columns=(Col("Protocol", "protocol"), Col("IP Address", "ip", ip), Col("Port", "port"),
                 Col("Program", "program")),
    ),
    Section(
        "nmap", "Nmap", "settings", "table", table="nmap",
        columns=(Col("Protocol", "protocol"), Col("IP Address", "ip", ip), Col("Port", "port"),
                 Col("Program", "program")),
    ),
    Section(
        "pagefile", "Pagefile", "settings", "table", table="pagefile",
        columns=(Col("Name", "name"), Col("Initial Size", "initial_size"),
                 Col("Max Size", "max_size"), Col("Size", "size")),
    ),
    Section(
        "policy", "Policy", "settings", "table", table="policy",
        columns=(Col("Type", "type"), Col("Name", "name"), Col("Value", "value")),
    ),
    Section(
        "print_queue", "Print Queue", "settings", "table", table="print_queue",
        columns=(Col("Model", "model"), Col("Manufacturer", "manufacturer"),
                 Col("Description", "description"), Col("Port Name", "port_name"),
                 Col("Shared", "shared"), Col("Share Name", "shared_name")),
    ),
    Section(
        "route", "Route", "settings", "table", table="route",
        columns=(Col("Destination", "destination", ip), Col("Mask", "mask", ip),
                 Col("Gateway", "next_hop", ip), Col("Metric", "metric"),
                 Col("Protocol", "protocol"), Col("Type", "type")),
    ),
    Section(
        "share", "Share", "settings", "table", table="share",
        columns=(Col("Name", "name"), Col("Description", "description"), Col("Path", "path"),
                 Col("Size", "size"), Col("Permissions", "users")),
    ),
    Section(
        "task", "Task", "settings", "table", table="task",
        columns=(Col("Name", "name"), Col("Status", "status"), Col("State", "state"),
                 Col("Task", "task"), Col("Next Run", "next_run"), Col("Last Run", "last_run")),
    ),
    Section(
        "user", "User", "settings", "table", table="user",
        columns=(Col("Name", "name"), Col("Full Name", "full_name"), Col("Caption", "caption"),
                 Col("SID", "sid"), Col("Type", "type"), Col("Status", "status"),
                 Col("Disabled", "disabled"), Col("Password Expires", "password_expires"),
                 Col("Password Last Changed", "password_last_changed"),
                 Col("Last Logon", "last_logon"), Col("Home", "home"), Col("Shell", "shell")),
    ),
    Section(
        "user_group", "User Group", "settings", "table", table="user_group",
        columns=(Col("Name", "name"), Col("Description", "description"), Col("SID", "sid"),
                 Col("Members", "members")),
    ),
    Section(
        "variable", "Variable", "settings", "table", table="variable",
        columns=(Col("Name", "name"), Col("Program", "program"), Col("Value", "value")),
    ),
    Section(
        "vm", "VM", "settings", "table", table="vm",
        columns=(Col("Name", "name"), Col("Type", "type"), Col("Memory", "memory_count"),
                 Col("CPU", "cpu_count"), Col("Status", "status"), Col("UUID", "uuid"),
                 Col("Config File", "config_file")),
    ),
)

SECTIONS_BY_KEY = {s.key: s for s in SECTIONS}

# Component tables that hold history and are filtered with current = 'y'.
CURRENT_TABLES = frozenset({
    "access_point", "antivirus", "arp", "bios", "certificate", "cli_config", "disk", "dns",
    "executable", "file", "firewall", "firewall_rule", "ip", "license", "log", "memory", "module",
    "monitor", "motherboard", "netstat", "network", "nmap", "optical", "pagefile", "partition",
    "policy", "print_queue", "processor", "radio", "route", "san", "scsi", "server", "service",
    "share", "software", "software_key", "sound", "task", "usb", "user", "user_group", "variable",
    "video", "vm", "windows",
})

# Fields Open-AudIT shows under "FirstWave" instead of "Fields".
FIRSTWAVE_FIELDS = frozenset({
    "nmis_active", "nmis_collect", "nmis_model", "nmis_netType", "nmis_ping", "nmis_port",
    "activated_NMIS", "activated_opConfig", "activated_opEvents",
})
