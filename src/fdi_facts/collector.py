"""Facts collector using Ansible setup module."""

import json
import subprocess
import os
import re
from typing import Any


class FactsCollector:
    """Collect system facts using Ansible and transform to Foreman format."""

    # Facts to filter out (not useful for discovery)
    FILTERED_PATTERNS = [
        r"^ansible_.*_python.*",
        r"^ansible_env.*",
        r"^ansible_selinux.*",
        r"^ansible_apparmor.*",
        r"^module_setup$",
        r"^gather_subset$",
    ]

    def __init__(self) -> None:
        self._compiled_filters = [re.compile(p) for p in self.FILTERED_PATTERNS]

    def collect(self) -> dict[str, Any]:
        """
        Collect facts from the system.
        Returns facts in Foreman-compatible format.
        """
        ansible_facts = self._collect_ansible_facts()
        foreman_facts = self._transform_to_foreman_format(ansible_facts)

        # Add discovery-specific facts
        foreman_facts.update(self._get_discovery_facts())

        return foreman_facts

    def _collect_ansible_facts(self) -> dict[str, Any]:
        """Collect facts using Ansible setup module."""
        try:
            result = subprocess.run(
                [
                    "ansible",
                    "localhost",
                    "-m", "setup",
                    "--connection=local",
                    "-o"  # One-line output
                ],
                capture_output=True,
                text=True,
                check=True,
                env={**os.environ, "ANSIBLE_LOAD_CALLBACK_PLUGINS": "0"}
            )

            # Parse the Ansible output
            # Format: localhost | SUCCESS => {...}
            output = result.stdout
            json_start = output.find("{")
            if json_start == -1:
                raise RuntimeError("Could not find JSON in Ansible output")

            json_str = output[json_start:]
            data = json.loads(json_str)

            return data.get("ansible_facts", {})

        except subprocess.CalledProcessError as e:
            raise RuntimeError(f"Ansible failed: {e.stderr}") from e
        except json.JSONDecodeError as e:
            raise RuntimeError(f"Failed to parse Ansible output: {e}") from e

    def _transform_to_foreman_format(self, ansible_facts: dict[str, Any]) -> dict[str, Any]:
        """Transform Ansible facts to Foreman-compatible format."""
        facts = {}

        # Network interfaces
        interfaces = ansible_facts.get("ansible_interfaces", [])
        facts["interfaces"] = ",".join(interfaces)

        for iface in interfaces:
            iface_key = f"ansible_{iface.replace('-', '_')}"
            iface_data = ansible_facts.get(iface_key, {})

            if iface_data:
                # MAC address
                mac = iface_data.get("macaddress")
                if mac and mac != "N/A":
                    facts[f"macaddress_{iface}"] = mac.lower()

                # IPv4 address
                ipv4 = iface_data.get("ipv4", {})
                if ipv4:
                    facts[f"ipaddress_{iface}"] = ipv4.get("address", "")

                # IPv6 addresses
                ipv6_list = iface_data.get("ipv6", [])
                if ipv6_list:
                    facts[f"ipaddress6_{iface}"] = ipv6_list[0].get("address", "")

        # Default IP and MAC (from default IPv4 interface)
        default_ipv4 = ansible_facts.get("ansible_default_ipv4", {})
        if default_ipv4:
            facts["ipaddress"] = default_ipv4.get("address", "")
            facts["macaddress"] = default_ipv4.get("macaddress", "").lower()

        # Memory
        facts["memorytotal"] = ansible_facts.get("ansible_memtotal_mb", 0)
        facts["memorysize_mb"] = ansible_facts.get("ansible_memtotal_mb", 0)

        # CPU
        facts["processorcount"] = ansible_facts.get("ansible_processor_count", 0)
        facts["processor_cores"] = ansible_facts.get("ansible_processor_cores", 0)
        facts["processor_vcpus"] = ansible_facts.get("ansible_processor_vcpus", 0)

        # System info
        facts["architecture"] = ansible_facts.get("ansible_architecture", "")
        facts["hardwaremodel"] = ansible_facts.get("ansible_machine", "")

        # Product info
        product_name = ansible_facts.get("ansible_product_name", "")
        facts["productname"] = product_name
        facts["manufacturer"] = ansible_facts.get("ansible_system_vendor", "")

        # Serial and UUID
        facts["serialnumber"] = ansible_facts.get("ansible_product_serial", "")
        facts["uuid"] = ansible_facts.get("ansible_product_uuid", "")

        # BIOS info
        facts["bios_vendor"] = ansible_facts.get("ansible_bios_vendor", "")
        facts["bios_version"] = ansible_facts.get("ansible_bios_version", "")
        facts["bios_date"] = ansible_facts.get("ansible_bios_date", "")

        # OS info
        facts["operatingsystem"] = ansible_facts.get("ansible_distribution", "")
        facts["operatingsystemrelease"] = ansible_facts.get("ansible_distribution_version", "")
        facts["osfamily"] = ansible_facts.get("ansible_os_family", "")

        # Hostname
        facts["fqdn"] = ansible_facts.get("ansible_fqdn", "")
        facts["hostname"] = ansible_facts.get("ansible_hostname", "")
        facts["domain"] = ansible_facts.get("ansible_domain", "")

        # Virtualization
        facts["virtual"] = ansible_facts.get("ansible_virtualization_type", "physical")
        facts["is_virtual"] = ansible_facts.get("ansible_virtualization_role", "") == "guest"

        # Block devices / disks
        devices = ansible_facts.get("ansible_devices", {})
        disk_info = []
        for device, info in devices.items():
            if info.get("removable") == "0":
                size = info.get("size", "0")
                disk_info.append(f"{device}:{size}")
        facts["blockdevices"] = ",".join(disk_info)

        # Filter and clean facts
        facts = {k: v for k, v in facts.items() if v not in (None, "", [], {})}

        return facts

    def _get_discovery_facts(self) -> dict[str, Any]:
        """Get discovery-specific facts."""
        facts = {}

        # Discovery boot interface - try to determine from kernel cmdline
        boot_mac = self._get_boot_interface_mac()
        if boot_mac:
            facts["discovery_bootif"] = boot_mac

        # Add environment-based configuration
        foreman_url = os.environ.get("FDI_FOREMAN_URL", "")
        if foreman_url:
            facts["discovery_proxy_uri"] = foreman_url

        return facts

    def _get_boot_interface_mac(self) -> str | None:
        """Try to determine the boot interface MAC address."""
        try:
            # Check kernel cmdline for BOOTIF parameter (set by PXE)
            with open("/proc/cmdline", "r") as f:
                cmdline = f.read()

            # BOOTIF format: BOOTIF=01-aa-bb-cc-dd-ee-ff
            for part in cmdline.split():
                if part.startswith("BOOTIF="):
                    mac = part.split("=")[1]
                    # Remove leading hardware type (01-)
                    if mac.startswith("01-"):
                        mac = mac[3:]
                    # Convert dashes to colons
                    return mac.replace("-", ":").lower()

        except (FileNotFoundError, IOError):
            pass

        # Fallback: use default interface MAC
        try:
            result = subprocess.run(
                ["ip", "route", "get", "1"],
                capture_output=True,
                text=True,
                check=True
            )
            # Parse output to find interface
            for part in result.stdout.split():
                if part.startswith("dev"):
                    continue
                # This is a simplistic parser - in reality we'd need more robust parsing
            return None
        except subprocess.CalledProcessError:
            return None


def main() -> None:
    """CLI entry point for testing."""
    collector = FactsCollector()
    facts = collector.collect()
    print(json.dumps(facts, indent=2))


if __name__ == "__main__":
    main()
