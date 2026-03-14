import folium


def create_map(datalist, path):
    """Create a Folium map with markers and save to an HTML file.

    Args:
        datalist: List of dicts with 'location' (lat, lon) and 'popup' keys.
        path: File path to save the generated HTML map.
    """
    m = folium.Map(
        location=[31.108860, 121.487364],
        zoom_start=9,
        tiles='OpenStreetMap',
    )
    for item in datalist:
        folium.Marker(
            location=item['location'],
            popup=item['popup'],
            icon=folium.Icon(),
        ).add_to(m)
    m.save(path)
