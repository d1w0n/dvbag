from scripts.instance import Instance
import pygame
import math
import random
import config

class Player(Instance):
    def __init__(self, window, sprite, x, y, width, height, health, speed):
        super().__init__("Player", "Player", sprite, window, x, y, width, height)
        self.health = health
        self.default_speed = speed
        self.speed = speed

        self.velocity_x = 0
        self.velocity_y = 0
        self.weapon = "Projectile"
        self.primary_ticks = 0
        self.primary_cooldown = 100
        self.damage_cooldown = 1000
        self.damage_ticks = 0
        self.secondary_ticks = 0
        self.secondary_cooldown = 50
        self.parry_ticks = 0
        self.parry_cooldown = 500
        self.dashing = False
        self.dash_ticks = 0
        self.dash_cooldown = 500
        self.dash_duration = 250
        self.trail_timer = 0
        self.magnet_range = 100
        self.xp = 0
        self.level = 0
        self._angle = 0

    def update_health_ui(self, ui_list):
        for element in ui_list:
            if element.name == "HealthBar": element.stat = self.health
            elif element.name == "HealthText": element.set_text("Health: " + str(self.health))

    def update_xp_ui(self, ui_list):
        for element in ui_list:
            if element.name == "ExperienceBar": element.stat = self.xp
            elif element.name == "LevelText": element.set_text("LVL: " + str(self.level))

    def recieve_damage(self, damage, data):
        self.damage_ticks = pygame.time.get_ticks()
        self.health -= damage
        data["camera"].add_shake(0.9, 50)
        data["ui"].add_ScreenEffect("DamageEffect", self._window, "assets/images/red.png", data["width"], data["height"], 1000, 100)
        self.update_health_ui(data["ui"].ui_lists["ui"])

    def change_weapon(self, data, name, primary_cooldown, secondary_cooldown):
        self.weapon = name
        self.primary_cooldown = primary_cooldown
        self.secondary_cooldown = secondary_cooldown
        for element in data["ui"].ui_lists["ui"]:
            if element.name == "WeaponText": element.set_text("weapon: " + self.weapon)
        
    def update(self, data): 
        self.nearby = data["instances"].get_nearby(self.x, self.y)
        if not self.invulnerable and (pygame.time.get_ticks() - self.damage_ticks) > self.damage_cooldown:
            for enemy in self.nearby["Enemy"]:
                if enemy.type not in ("Enemy", "ChargerEnemy"): continue
                if self.get_collision(enemy): self.recieve_damage(enemy.damage, data)

            for projectile in self.nearby["Projectile"]:
                if not projectile.type == "EnemyProjectile": continue
                if self.get_collision(projectile): self.recieve_damage(projectile.damage, data)

        for particle in self.nearby["Particle"]:
            if particle.type == "EnemyParticle":
                if not self.health < 100: continue
                if not self.get_collision(particle): continue
                self.health += particle.value
                if self.health > 100: self.health = 100
                self.update_health_ui(data["ui"].ui_lists["ui"])

            if not particle.type == "ExperienceParticle": continue
            if not self.get_collision(particle): continue
            self.xp += particle.value
            if self.xp >= 100:
                self.level += 1
                self.xp -= 100
                for _ in range(15): 
                    _random_size = random.randint(36, 60)
                    data["instances"].add_LevelParticle(self._window, self.x, self.y, _random_size, _random_size, random.randint(0, 360), random.randint(5, 15), 0.9, random.randint(1000, 2000), random.randint(1, 3) / 100)

            self.update_xp_ui(data["ui"].ui_lists["ui"])

        key = pygame.key.get_pressed()
        if key[pygame.K_LSHIFT] and not self.dashing and (pygame.time.get_ticks() - self.dash_ticks) > self.dash_cooldown:
            self.dash_ticks = pygame.time.get_ticks()
            self.dashing = True
            self.invulnerable = True
            self.speed = self.default_speed * 2

        if self.dashing and (pygame.time.get_ticks() - self.dash_ticks) > self.dash_duration:
            self.dash_ticks = pygame.time.get_ticks()
            self.dashing = False
            self.invulnerable = False
            self.speed = self.default_speed

        if key[pygame.K_1]: self.change_weapon(data, "Projectile", 100, 50)
        elif key[pygame.K_2]: self.change_weapon(data, "Shotgun", 200, 1000)
        elif key[pygame.K_3]: self.change_weapon(data, "Melee", 200, 500)

        self._dx, self._dy = 0, 0
        if key[pygame.K_w]: self._dy = -self.speed
        if key[pygame.K_a]: self._dx = -self.speed
        if key[pygame.K_s]: self._dy = self.speed
        if key[pygame.K_d]: self._dx = self.speed
        # player movement.

        if self.health <= 0 and not config.IMMORTAL: self.remove = True

    def tick(self, data):
        self.velocity_x, self.velocity_y = self.get_velocity(self._dx, self._dy, self.speed)
        self.velocity_x *= data["delta_time"]
        self.velocity_y *= data["delta_time"]
        self.x += self.velocity_x
        if self.get_wall_collision(data): self.x -= self.velocity_x
        self.y += self.velocity_y
        if self.get_wall_collision(data): self.y -= self.velocity_y
        # adds x and y by velocities, if colliding with an object, revert x or y velocity change.

        mouse_x, mouse_y = pygame.mouse.get_pos()
        self._mouse_dx = mouse_x - (self.x - data["camera"].x)
        self._mouse_dy = mouse_y - (self.y - data["camera"].y)
        self._angle = -math.degrees(math.atan2(self._mouse_dy, self._mouse_dx))
        # determine sprite rotation angle.

        if not self.invulnerable:
            if pygame.key.get_pressed()[pygame.K_f] and (pygame.time.get_ticks() - self.parry_ticks) > self.parry_cooldown:
                self.parry_ticks = pygame.time.get_ticks()
                data["instances"].add_Parry(self._window, self.x, self.y, 96, 96, "Player", 200, 10)
                data["camera"].add_shake(0.8, 10)
            # if f is down, create a parry instance that reflects enemy projectiles and indicated attacks.

            if pygame.mouse.get_pressed()[0] and (pygame.time.get_ticks() - self.primary_ticks) > self.primary_cooldown:
                self.primary_ticks = pygame.time.get_ticks()
                match self.weapon:
                    case "Projectile":
                        data["instances"].add_Projectile(self._window, "Projectile", "assets/images/placeholder.png", self.x, self.y, 24, 24, math.degrees(math.atan2(mouse_y + data["camera"].y - self.y, mouse_x + data["camera"].x - self.x)), 24, 1, 25)
                        for _ in range(3): data["instances"].add_ProjectileParticle(self._window, "assets/images/dot.png", self.x, self.y, 12, 12, math.degrees(math.atan2(mouse_y + data["camera"].y - self.y, mouse_x + data["camera"].x - self.x)) + random.randint(-45, 45), 15, 1, 250)
                        data["camera"].add_shake(0.8, 7)

                    case "Shotgun":
                        for _ in range(5): data["instances"].add_Beam(self._window, self.x, self.y, 24, 24, math.degrees(math.atan2(mouse_y + data["camera"].y - self.y, mouse_x + data["camera"].x - self.x)) + random.randint(-30, 30), 15)
                        for _ in range(5): data["instances"].add_ProjectileParticle(self._window, "assets/images/magentadot.png", self.x, self.y, 12, 12, math.degrees(math.atan2(mouse_y + data["camera"].y - self.y, mouse_x + data["camera"].x - self.x)) + random.randint(-45, 45), 20, 1, 150)
                        data["camera"].add_shake(0.9, 10)

                    case "Melee": data["instances"].add_Melee(self._window, self.x, self.y, 144, 144, "Player", 100, 50)

            if pygame.mouse.get_pressed()[2] and (pygame.time.get_ticks() - self.secondary_ticks) > self.secondary_cooldown:
                self.secondary_ticks = pygame.time.get_ticks()
                match self.weapon:
                    case "Projectile":
                        data["instances"].add_Beam(self._window, self.x, self.y, 24, 24, math.degrees(math.atan2(mouse_y + data["camera"].y - self.y, mouse_x + data["camera"].x - self.x)), 15)
                        for _ in range(3): data["instances"].add_ProjectileParticle(self._window, "assets/images/magentadot.png", self.x, self.y, 12, 12, math.degrees(math.atan2(mouse_y + data["camera"].y - self.y, mouse_x + data["camera"].x - self.x)) + random.randint(-45, 45), 20, 1, 150)
                        data["camera"].add_shake(0.8, 5)

                    case "Shotgun":
                        data["instances"].add_BombProjectile(self._window, "assets/images/placeholder.png", self.x, self.y, 24, 24, math.degrees(math.atan2(mouse_y + data["camera"].y - self.y, mouse_x + data["camera"].x - self.x)), 10, 0.9, 1000, 192, 100)
                        data["camera"].add_shake(0.9, 25)

        data["camera"].target(self.x - data["width"] / 2 + (mouse_x - data["width"] / 2) / 4, self.y - data["height"] / 2 + (mouse_y - data["height"] / 2) / 4, data["delta_time"])
        # smooths camera position to mouse and player position.

        if self.dashing: self.trail_timer += data["delta_time"]
        if self.trail_timer >= 1:
            self.trail_timer = 0
            data["instances"].add_AfterImage(self._window, self.spritepath, self.x, self.y, self.width, self.height, self._angle, 250, 125, -1)
        
    def render(self, camera):
        _rotated = pygame.transform.rotate(self._sprite, self._angle)
        _rect = _rotated.get_rect(center=(self.x - camera.x + camera.shake_x, self.y - camera.y + camera.shake_y))
        self._window.blit(_rotated, _rect.topleft)