import requests
from google.transit import gtfs_realtime_pb2
import time
import pygame

# ASCII ART FOR THE FROTHERS
print(r"""
      ___________   _______________________________________^__
 ___   ___ |||  ___   ___   ___    ___ ___  |   __  ,----\
|   | |   |||| |   | |   | |   |  |   |   | |  |  | |_____\
|___| |___|||| |___| |___| |___|  | O | O | |  |  |        \
           |||                    |___|___| |  |__|         )
___________|||______________________________|______________/
           |||                                        /--------
-----------'''---------------------------------------'

      """)
print("Welcome Frothers, to the DENVER TRAIN TRACKER")

# Complete stop mapping from RTD's stops.txt
stop_names = {
    # N Line stations (from downloaded stops.txt)
    "34668": "Union Station",  # platform ID, not stop
    "35246": "48th & Brighton-National Western Station Track 1",
    "35247": "48th & Brighton-National Western Station Track 1",  # Another platform
    "35248": "Commerce City - 72nd Station Track 1",
    "35249": "Commerce City - 72nd Station Track 2",
    "35250": "Original Thornton - 88th Station Track 1",
    "35251": "Original Thornton - 88th Station Track 2",
    "35252": "Thornton Crossroads - 104th Station Track 1",
    "35253": "Thornton Crossroads - 104th Station Track 2",
    "35254": "Northglenn - 112th Station Track 1",
    "35255": "Northglenn - 112th Station Track 2",
    "35256": "Eastlake & 124th Station Gate A",
    "35257": "Eastlake & 124th Station Gate B",
    
    # Stop IDs for Union Station
    "33727": "Union Station",
    "34326": "Union Station Gate B7",
    "34327": "Union Station Gate B8",
    "34328": "Union Station Gate B9",
    "34329": "Union Station Gate B10",
    "34330": "Union Station Gate B11",
    "34324": "Union Station Gate B5",
    "34325": "Union Station Gate B6",
    "25430": "Union Station Track 11",
    "25434": "Union Station Track 12",
    "34667": "Union Station Track 1",
    "34668": "Union Station Track 2",
}

# Initialize Pygame
pygame.init()

# Screen dimensions
WIDTH = 600
HEIGHT = 500
CELL_SIZE = 60

# Colors
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
GREEN = (0, 255, 0)
RED = (255, 0, 0)
BLUE = (0, 100, 255)
YELLOW = (255, 255, 0)
GRAY = (128, 128, 128)

# Create the screen
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("N Line Train Matrix")
font = pygame.font.Font(None, 24)
small_font = pygame.font.Font(None, 18)

# N Line stations in order (south to north)
stations = [
    "Union Station",
    "48th & Brighton", 
    "Commerce City",
    "Original Thornton",
    "Thornton Crossroads", 
    "Northglenn",
    "Eastlake/124th"
]

# Create a mapping from stop_ids to station indices
stop_to_station = {}
for stop_id, name in stop_names.items():
    for i, station in enumerate(stations):
        if station in name:
            stop_to_station[stop_id] = i
            break

# Matrix to store train positions
# Each row is a station, each column is a track (just 1 for now)
matrix = [[0] for _ in range(len(stations))]

# Store train info for display
trains = {}  # vehicle_id -> {direction, color_index}

def fetch_train_data():
    """Fetch RTD data and update the matrix"""
    global matrix, trains
    
    url = "https://open-data.rtd-denver.com/files/gtfs-rt/rtd/TripUpdate.pb"
    
    try:
        response = requests.get(url)
        feed = gtfs_realtime_pb2.FeedMessage()
        feed.ParseFromString(response.content)
        
        # Reset matrix (all zeros)
        matrix = [[0] for _ in range(len(stations))]
        trains = {}
        
        now = int(time.time())
        train_count = 0
        
        for entity in feed.entity:
            if entity.HasField("trip_update"):
                trip_update = entity.trip_update
                trip = trip_update.trip
                
                if trip.route_id == "117N":  # N Line only
                    train_count += 1
                    vehicle_id = trip_update.vehicle.label if trip_update.HasField("vehicle") else f"Train {train_count}"
                    
                    # Store direction (0 = north to 124th, 1 = south to Union)
                    direction = trip.direction_id
                    
                    # Find which station this train is at or heading to
                    for stop in trip_update.stop_time_update:
                        stop_id = stop.stop_id
                        if stop_id in stop_to_station:
                            station_idx = stop_to_station[stop_id]
                            
                            # Check if train is currently at this stop
                            if stop.arrival.time <= now:
                                # Train is at this station
                                matrix[station_idx][0] = train_count
                                trains[train_count] = {
                                    'vehicle': vehicle_id,
                                    'direction': direction,
                                    'station': station_idx
                                }
                                break
        
        print(f"\n=== Updated Train Positions ({time.strftime('%I:%M:%S %p')}) ===")
        print(f"Found {train_count} N Line trains")
        
        # Also print the text output like before
        for entity in feed.entity:
            if entity.HasField("trip_update"):
                trip_update = entity.trip_update
                trip = trip_update.trip
                
                if trip.route_id == "117N":
                    if trip.direction_id == 0:
                        direction = "NORTHBOUND to 124th/Eastlake"
                    else:
                        direction = "SOUTHBOUND to Union Station"
                    
                    vehicle = trip_update.vehicle.label if trip_update.HasField("vehicle") else "Unknown"
                    print(f"\n🚆 Train {vehicle} - {direction}")
                    
                    # Find next stop
                    next_stop = None
                    for stop in trip_update.stop_time_update:
                        if stop.arrival.time > now:
                            next_stop = stop
                            break
                    
                    if next_stop:
                        stop_id = next_stop.stop_id
                        stop_name = stop_names.get(stop_id, f"Unknown Stop ({stop_id})")
                        
                        # Clean up name
                        for station in stations:
                            if station in stop_name:
                                stop_name = station
                                break
                        
                        arrival_time = next_stop.arrival.time
                        minutes_until = (arrival_time - now) // 60
                        
                        print(f"   Next stop: {stop_name}")
                        print(f"   Arrives in: {minutes_until} minutes")
        
        print("-" * 40)
        
    except Exception as e:
        print(f"Error fetching data: {e}")

# Initial fetch
fetch_train_data()

# Main loop
running = True
last_update = time.time()
update_interval = 61  # seconds

while running:
    current_time = time.time()
    
    # Handle Pygame events
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_SPACE:
                # Manual update with spacebar
                fetch_train_data()
                last_update = current_time
    
    # Auto-update every 15 seconds
    if current_time - last_update >= update_interval:
        fetch_train_data()
        last_update = current_time
    
    # Clear screen
    screen.fill(BLACK)
    
    # Draw title
    title = font.render("N LINE TRAIN MATRIX", True, WHITE)
    screen.blit(title, (WIDTH//2 - 100, 10))
    
    # Draw last update time
    time_str = f"Last update: {time.strftime('%I:%M:%S %p', time.localtime(last_update))}"
    update_text = small_font.render(time_str, True, GRAY)
    screen.blit(update_text, (WIDTH - 200, HEIGHT - 30))
    
    # Draw instruction
    instr_text = small_font.render("Press SPACE to refresh", True, GRAY)
    screen.blit(instr_text, (10, HEIGHT - 30))
    
    # Draw the matrix grid
    for row in range(len(stations)):
        for col in range(len(matrix[row])):
            x = col * CELL_SIZE + 100
            y = row * CELL_SIZE + 60
            
            # Draw cell border
            pygame.draw.rect(screen, WHITE, (x, y, CELL_SIZE, CELL_SIZE), 2)
            
            # Draw station name on the left
            if col == 0:
                text = small_font.render(stations[row], True, WHITE)
                screen.blit(text, (x - 90, y + 20))
            
            # Draw train if present
            if matrix[row][col] > 0:
                train_num = matrix[row][col]
                
                # Different colors for different trains
                if train_num % 2 == 0:
                    color = GREEN
                else:
                    color = BLUE
                
                # If we have direction info, use it for color
                if train_num in trains:
                    if trains[train_num]['direction'] == 0:  # Northbound
                        color = GREEN
                    else:  # Southbound
                        color = YELLOW
                
                # Draw train circle
                pygame.draw.circle(screen, color, (x + CELL_SIZE//2, y + CELL_SIZE//2), 20)
                
                # Draw train number/name
                train_label = small_font.render(str(train_num), True, BLACK)
                screen.blit(train_label, (x + CELL_SIZE//2 - 5, y + CELL_SIZE//2 - 8))
    
    # Draw legend
    legend_y = HEIGHT - 100
    pygame.draw.circle(screen, GREEN, (120, legend_y), 12)
    text = small_font.render("Northbound", True, WHITE)
    screen.blit(text, (140, legend_y - 8))
    
    pygame.draw.circle(screen, YELLOW, (260, legend_y), 12)
    text = small_font.render("Southbound", True, WHITE)
    screen.blit(text, (280, legend_y - 8))
    
    # Update display
    pygame.display.flip()
    
    # Small delay to prevent high CPU usage
    time.sleep(0.1)

pygame.quit()