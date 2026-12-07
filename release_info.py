"""Offline version and dependency diagnostics; never reads secret values."""
import sys
from importlib.metadata import version, PackageNotFoundError

VERSION = '1.0.0'
MIN_PYTHON = (3, 11)
OPTIONAL = ('python-docx', 'reportlab', 'python-pptx', 'openpyxl')


def environment_report():
    packages = {}
    for name in OPTIONAL:
        try:
            packages[name] = version(name)
        except PackageNotFoundError:
            packages[name] = None
    return {
        'version': VERSION,
        'release_status': 'local_release_candidate',
        'python': '.'.join(str(x) for x in sys.version_info[:3]),
        'python_supported': sys.version_info[:2] >= MIN_PYTHON,
        'virtual_environment': sys.prefix != sys.base_prefix,
        'optional_document_packages': packages,
        'document_packages_present': all(packages.values()),
        'network_tested': False,
    }
