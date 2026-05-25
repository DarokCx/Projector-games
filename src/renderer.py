import random
from dataclasses import dataclass

import pygame


@dataclass
class Particle:
    x: float
    y: float
    vx: float
    vy: float
    radius: int
    color: tuple[int, int, int]


class ParticleRenderer:
    """Simple Pygame particle field reacting to calibrated blob coordinates."""

    def __init__(self, width: int, height: int, fullscreen: bool, config: dict) -> None:
        self.width = width
        self.height = height
        self.fullscreen = fullscreen
        self.config = config
        self.screen: pygame.Surface | None = None
        self.clock = pygame.time.Clock()
        self.particles: list[Particle] = []

    def start(self) -> None:
        pygame.init()
        self._create_window()
        self._create_particles()

    def toggle_fullscreen(self) -> None:
        self.fullscreen = not self.fullscreen
        self._create_window()

    def handle_events(self) -> list[str]:
        actions: list[str] = []
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                actions.append("quit")
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_q:
                    actions.append("quit")
                elif event.key == pygame.K_c:
                    actions.append("calibrate")
                elif event.key == pygame.K_d:
                    actions.append("debug")
                elif event.key == pygame.K_f:
                    actions.append("fullscreen")
                elif event.key == pygame.K_s:
                    actions.append("save")
        return actions

    def update(self, interaction_points: list[tuple[int, int]]) -> None:
        radius = float(self.config["interaction_radius"])
        speed = float(self.config["particle_speed"])

        for particle in self.particles:
            for px, py in interaction_points:
                dx = particle.x - px
                dy = particle.y - py
                distance_sq = dx * dx + dy * dy
                if 1.0 < distance_sq < radius * radius:
                    force = (1.0 - distance_sq / (radius * radius)) * speed
                    distance = distance_sq ** 0.5
                    particle.vx += (dx / distance) * force
                    particle.vy += (dy / distance) * force

            particle.vx *= 0.94
            particle.vy *= 0.94
            particle.x += particle.vx
            particle.y += particle.vy

            if particle.x < 0 or particle.x > self.width:
                particle.vx *= -0.7
                particle.x = max(0, min(self.width, particle.x))
            if particle.y < 0 or particle.y > self.height:
                particle.vy *= -0.7
                particle.y = max(0, min(self.height, particle.y))

    def draw(self, interaction_points: list[tuple[int, int]], calibrated: bool) -> None:
        if self.screen is None:
            return

        self.screen.fill((8, 12, 16))
        for particle in self.particles:
            pygame.draw.circle(
                self.screen,
                particle.color,
                (int(particle.x), int(particle.y)),
                particle.radius,
            )

        for point in interaction_points:
            pygame.draw.circle(self.screen, (255, 245, 140), point, 18, 2)

        if not calibrated:
            self._draw_calibration_target()

        pygame.display.flip()
        self.clock.tick(60)

    def stop(self) -> None:
        pygame.quit()

    def _create_window(self) -> None:
        flags = pygame.FULLSCREEN if self.fullscreen else 0
        self.screen = pygame.display.set_mode((self.width, self.height), flags)
        pygame.display.set_caption("Interactive floor prototype")

    def _create_particles(self) -> None:
        count = int(self.config["particle_count"])
        palette = [(95, 210, 255), (255, 255, 255), (120, 235, 185), (255, 205, 105)]
        self.particles = [
            Particle(
                x=random.uniform(0, self.width),
                y=random.uniform(0, self.height),
                vx=random.uniform(-0.2, 0.2),
                vy=random.uniform(-0.2, 0.2),
                radius=random.randint(2, 4),
                color=random.choice(palette),
            )
            for _ in range(count)
        ]

    def _draw_calibration_target(self) -> None:
        if self.screen is None:
            return

        margin = 40
        color = (255, 0, 180)
        points = [
            (margin, margin),
            (self.width - margin, margin),
            (self.width - margin, self.height - margin),
            (margin, self.height - margin),
        ]
        pygame.draw.lines(self.screen, color, True, points, 3)
        for point in points:
            pygame.draw.circle(self.screen, color, point, 10)
