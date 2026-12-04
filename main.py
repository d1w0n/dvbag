import time
_start_time = time.perf_counter()
print("\nLoading...")

import random
import csv
import sys
import os
try: import pygame
except ModuleNotFoundError: raise ModuleNotFoundError("Pygame is not installed. Please install Pygame using your package manager!")
import config
from scripts.room import Room
from scripts.camera import Camera
from scripts.instance_managers import *

pygame.init()
width, height = 800, 600
window = pygame.display.set_mode([width, height])
# creates a window with the specified width and height.

running = True
clock = pygame.time.Clock()
removals = 0
tick_pause = 0
if config.DEBUG: debug_ticks = 0
# variable initialization.

data = {
    "ui": UIList("ScreenEffect", "ui"),
    "delta_time": 60
}
# initializes menu data.

data["ui"].add_Text("Title", window, 0, 0, 96, "this is technically a menu", (0, 0, 0))
# initialize menu ui elements.

print("Loaded. (" + str(time.perf_counter() - _start_time) + " seconds)")
while not config.MENU_SKIP and running:
    if pygame.key.get_pressed()[pygame.K_ESCAPE]: running = False
    for event in pygame.event.get():
        if event.type == pygame.QUIT: running = False

    window.fill((255, 255, 255))
    if pygame.key.get_pressed()[pygame.K_RETURN] or pygame.key.get_pressed()[pygame.K_SPACE]: break
    data["ui"].ui_render()
    pygame.display.flip()
    data["delta_time"] = (clock.tick() / 1000) * 60
# menu loop.

_start_time = time.perf_counter()
print("Loading save...")
enemy_ticks = 0
projectile_enemy_ticks = 0
_save_has_player = False
score = 0
tick_pause = 0
# main gameplay loop variables.

data = {
    "delta_time": 60,
    "width": width,
    "height": height,
    "room": Room(width * 1.5, width * 1.5),
    "camera": Camera(window, -width / 2, -height / 2, width, height, 0.1),
    "instances": InstanceLists("Particle", "Projectile", "Enemy", "Player"), # instance supertypes.
    "ui": UIList("ScreenEffect", "ui"), # element supertypes.
    "objects": ObjectList(True, False), # object static status.
    "score": 0,
    "tick_pause": 0
}
# initialize main loop data.

save_path = os.path.join(config.BASE_DIR, "saves", "save.csv") # get save file location.
if os.path.exists(save_path):
    try:
        with open(save_path, "r") as save:
            csv_reader = csv.DictReader(save)
            for row in csv_reader:
                if row["instance"] == "Player":
                    _save_has_player = True
                    data["instances"].add_Player(window, "assets/images/placeholder.png", float(row["x"]), float(row["y"]), 48, 48, 100, 8)
                    data["camera"].x = float(row["x"]) - width / 2
                    data["camera"].y = float(row["y"]) - height / 2
                # sets player position to saved position.
                    
                if not config.NO_ENEMIES:
                    match row["instance"]:
                        case "Enemy": data["instances"].add_Enemy(window, "Enemy", "assets/images/placeholder_red.png", float(row["x"]), float(row["y"]), 48, 48, 100, 3, 10)
                        case "ProjectileEnemy": data["instances"].add_ProjectileEnemy(window, float(row["x"]), float(row["y"]), 48, 48, random.randint(70, 100), random.randint(3, 5), 10, 300, 1000)
                        case "ChargerEnemy": data["instances"].add_ChargerEnemy(window, float(row["x"]), float(row["y"]), 48, 48, random.randint(70, 100), random.randint(5, 7), 10, 200)
                        #case _: print("Warning: Untracked entity in save file (Entity type: " + row["instance"] + ")")

    except: print("\nSave file data is corrupted! Creating a new save file...\n")
# if there is a save file, load the instances with their positions from there.

else: print("\nSave file not found. Creating a new save file...\n")
# creates a new save file if the file is not found (happens when cloning the github repository.)

if not _save_has_player:
    data["instances"] = InstanceLists("Particle", "Projectile", "Enemy", "Player")
    data["instances"].add_Player(window, "assets/images/placeholder.png", 0, 96, 48, 48, 100, 8)
    if config.NO_ENEMIES: data["instances"].add_Enemy(window, "Enemy", "assets/images/placeholder_red.png", data["room"].width / 4, 0, 48, 48, 100, 3, 10)
# if the player was removed in the save, start from a clean slate.

data["objects"].add_Wall(window, 0, 0, 48, 48)

for instance in data["instances"].add_instances:
    if not instance.type == "Player": continue
    data["ui"].add_Bar("HealthBar", window, 0, 0, width, 50, (0, 255, 0), instance.health, 100)
    data["ui"].add_Text("HealthText", window, 10, 60, 36, "Health: " + str(instance.health), (0, 255, 0))
    data["ui"].add_Text("WeaponText", window, width - 250, height - 50, 36, "weapon: " + instance.weapon, (255, 0, 0))
    data["ui"].add_Bar("ExperienceBar", window, width / 2, 50, width / 2, 25, (0, 255, 255), instance.xp, 100)
    data["ui"].add_Text("LevelText", window, width / 2, 75, 36, "LVL: " + str(instance.level), (0, 255, 255))

if config.IMMORTAL:
    for element in data["ui"].ui_lists["ui"]:
        if element.name == "HealthText": data["ui"].add_Text("ImmortalText", window, 10, element.y + 30, 36, "(IMMORTAL)", (0, 255, 0))

if config.SHOW_FPS: data["ui"].add_Text("FPSText", window, 10, height / 2, 24, "FPS: " + str(math.floor(clock.get_fps())), (0, 0, 0))
data["ui"].add_Text("ScoreText", window, 10, height - 50, 48, "Score: " + str(data["score"]), (0, 0, 0))
# initialize main loop ui elements.

print("Loaded. (" + str(time.perf_counter() - _start_time) + " seconds)") # prints successful load with elapsed time.

while running: # main loop. 
    if pygame.key.get_pressed()[pygame.K_ESCAPE]: running = False
    for event in pygame.event.get():
        if event.type == pygame.QUIT: running = False
    # checks for quit events and if the escape key is pressed to end the program. 

    if pygame.key.get_pressed()[pygame.K_p]:
        data["room"] = Room(width * 2, height) 
        for instance in data["instances"].all_instances["Player"]:
            if not instance.type == "Player": continue
            instance.x = 0
            instance.y = (data["room"].height / 2) - instance.height
    # TODO temporary. implement ACTUAL room changing later

    window.fill((255, 255, 255)) # fills the window with white to clear previous frames.
    data["camera"].shake_decay(data["delta_time"])
    data["instances"].append_queued() # move instances from add_instances to all_instances dict.
    data["objects"].append_objects()
    data["instances"].remove_instances()
    data["objects"].remove_objects()

    for supertype in data["instances"].all_instances.keys():
        for instance in data["instances"].all_instances[supertype]:
            if instance.can_pre_update: instance.pre_update(data)
    # runs pre-update for instances that have that priority.

    data["instances"].create_grid()
    for supertype in data["instances"].all_instances.keys():
        for instance in data["instances"].all_instances[supertype]: instance.update(data)
    # updates each instance before doing anything.

    if not config.NO_ENEMIES:
        if (pygame.time.get_ticks() - enemy_ticks) > 3000: 
            enemy_ticks = pygame.time.get_ticks()
            data["instances"].add_ChargerEnemy(window, random.randint(round(-data["room"].width / 2), round(data["room"].width / 2)), random.randint(round(-data["room"].height / 2), round(data["room"].height / 2)), 48, 48, random.randint(70, 100), random.randint(5, 7), 10, 200)
        # every second, create an enemy instance at a random position in the room with random health and speed.

        if (pygame.time.get_ticks() - projectile_enemy_ticks) > 3000: 
            projectile_enemy_ticks = pygame.time.get_ticks()
            data["instances"].add_ProjectileEnemy(window, random.randint(round(-data["room"].width / 2), round(data["room"].width / 2)), random.randint(round(-data["room"].height / 2), round(data["room"].height / 2)), 48, 48, random.randint(70, 100), random.randint(3, 5), 10, 300, 1000)
        # every second, create a projectile enemy instance at a random position in the room with random health and speed.

    for supertype in data["instances"].all_instances.keys():
        for instance in data["instances"].all_instances[supertype]:
            instance.tick(data) # performs instances next action after updating.
            if not instance.get_out_of_view(data["camera"]) or hasattr(instance, "always_render"): instance.render(data["camera"])
            # renders instances in view with camera attributes after ticking.

    if config.SHOW_FPS:
        for element in data["ui"].ui_lists["ui"]:
            if element.name == "FPSText": element.set_text("FPS: " + str(math.floor(clock.get_fps())))

    data["camera"].random_shake(data["delta_time"]) # assign USED camera shake attributes to a random integer.
    data["room"].render(window, (200, 200, 200), data["camera"])
    data["objects"].render_objects(data["camera"])
    data["ui"].ui_render() # also removes ui elements.
    pygame.display.flip() # updates the display after rendering all instances.
    data["delta_time"] = (clock.tick() / 1000) * 60 # updates main loop at set tickrate. 
    if data["tick_pause"] > 0: data["tick_pause"] -= data["delta_time"]
    if data["tick_pause"] < 0: data["tick_pause"] = 0
    # pauses main loop for tick pause duration.

    if config.DEBUG and (pygame.time.get_ticks() - debug_ticks) > 5000: # type: ignore
        debug_ticks = pygame.time.get_ticks()
        print(f"\nUI: {data["ui"]}\n\nINSTANCES: {data["instances"]}")
# end of main loop.

_start_time = time.perf_counter()
print("\nSaving...")
save_data = [
    ["instance", "x", "y"]
]
# prepares program data for save after quitting, starts with column labels.

for supertype in data["instances"].all_instances.keys():
        for instance in data["instances"].all_instances[supertype]: save_data.append([instance.type, str(int(instance.x)), str(int(instance.y))])
# adds player data to the save.

with open(save_path, mode="w", newline="") as save:
    writer = csv.writer(save)
    writer.writerows(save_data)
# writes completed data to the save. (currently just acts as placeholder)

print("Saved. (" + str(time.perf_counter() - _start_time) + " seconds)\nProgram Successfully Ended\n") # prints successful save with elapsed time.
pygame.quit()
sys.exit()