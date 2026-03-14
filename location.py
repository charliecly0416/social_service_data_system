import requests
from config import Config


def gd_map(addr):
    """Geocode an address to longitude,latitude string via Amap API.

    Args:
        addr: Address string (city prefix '上海市' is added automatically).

    Returns:
        'longitude,latitude' string, or None on failure.
    """
    params = {
        'key': Config.AMAP_KEY,
        'address': '上海市' + addr,
    }
    url = 'https://restapi.amap.com/v3/geocode/geo'
    result = requests.get(url, params=params).json()
    if result['status'] == '1':
        return result['geocodes'][0]['location']
    return None


def gd_address(addr):
    """Look up the formatted address for a given address via Amap API.

    Args:
        addr: Address string (city prefix '上海市' is added automatically).

    Returns:
        Formatted address string, or None on failure.
    """
    params = {
        'key': Config.AMAP_KEY,
        'address': '上海市' + addr,
    }
    url = 'https://restapi.amap.com/v3/geocode/geo'
    result = requests.get(url, params=params).json()
    if result['status'] == '1':
        return result['geocodes'][0]['formatted_address']
    return None


def gd_route(start, end, mode):
    """Get driving route steps between two coordinate points via Amap API.

    Args:
        start: Origin as 'longitude,latitude'.
        end: Destination as 'longitude,latitude'.
        mode: Driving strategy (integer).

    Returns:
        List of route step dicts, or None on failure.
    """
    params = {
        'key': Config.AMAP_KEY,
        'origin': start,
        'destination': end,
        'strategy': mode,
    }
    url = 'https://restapi.amap.com/v3/direction/driving'
    result = requests.get(url, params=params).json()
    if result['status'] == '1':
        return result['route']['paths'][0]['steps']
    return None
