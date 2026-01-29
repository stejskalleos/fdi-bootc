import ipaddress
from textual.validation import Validator, ValidationResult

# TODO: Add IPv6 support
class IPValidator(Validator):
    def validate(self, value: str) -> ValidationResult:
        if not value:
            return self.success()
        try:
            ipaddress.IPv4Address(value)
            return self.success()
        except ValueError:
            return self.failure("Invalid IP address format")

class NetmaskValidator(Validator):
    def validate(self, value: str) -> ValidationResult:
        if not value:
            return self.success()
        # Try CIDR notation (e.g., /24 or just 24)
        cidr_value = value.lstrip("/")
        try:
            cidr = int(cidr_value)
            if 0 <= cidr <= 32:
                return self.success()
        except ValueError:
            pass
        # Try dotted decimal notation
        try:
            ipaddress.IPv4Address(value)
            return self.success()
        except ValueError:
            return self.failure("Invalid netmask format (use /24 or 255.255.255.0)")
