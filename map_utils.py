import folium
import json
from folium.features import GeoJsonTooltip

def load_geojson(file_path):
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        return None

def create_price_map(df_prices, geo_data, commodity):
    # Center the map on Tamil Nadu
    m = folium.Map(location=[10.5, 78.5], zoom_start=7)

    # Add district data to GeoJSON
    for feature in geo_data['features']:
        district_name = feature['properties']['DISTRICT'].lower()
        matching_price = df_prices[df_prices['District'] == district_name]
        if not matching_price.empty:
            feature['properties']['price'] = matching_price['Price'].values[0]
        else:
            feature['properties']['price'] = 'No data'

    # Create choropleth layer
    folium.GeoJson(
        geo_data,
        name="Districts",
        tooltip=GeoJsonTooltip(
            fields=['DISTRICT', 'price'],
            aliases=['District:', f'{commodity.capitalize()} Price:'],
            localize=True,
            sticky=False
        ),
        style_function=lambda feature: {
            'fillColor': '#74c476' if isinstance(feature['properties']['price'], (int, float)) else '#f7f7f7',
            'color': 'black',
            'weight': 0.5,
            'dashArray': '5, 5',
            'fillOpacity': 0.7
        },
    ).add_to(m)

    folium.LayerControl().add_to(m)
    return m
