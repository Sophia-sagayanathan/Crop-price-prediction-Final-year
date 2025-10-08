import folium
import pandas as pd

# Mocked region-wise crop price trends
data = {
    'Region': ['Delhi', 'Mumbai', 'Kolkata', 'Chennai', 'Bangalore'],
    'Latitude': [28.7041, 19.0760, 22.5726, 13.0827, 12.9716],
    'Longitude': [77.1025, 72.8777, 88.3639, 80.2707, 77.5946],
    'Avg_Price': [2500, 2300, 2700, 2200, 2600]  # Example ₹/Qtl prices
}

df = pd.DataFrame(data)

# Create the base map
m = folium.Map(location=[23.2599, 77.4126], zoom_start=5)  # Centered on India

# Add circle markers
for _, row in df.iterrows():
    folium.CircleMarker(
        location=[row['Latitude'], row['Longitude']],
        radius=7,
        popup=f"{row['Region']}: ₹{row['Avg_Price']} per Qtl",
        color='green',
        fill=True,
        fill_color='green'
    ).add_to(m)

# Save the map
m.save('templates/map.html')
