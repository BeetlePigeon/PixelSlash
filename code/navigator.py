class Navigator:
    """
    Navigator is a container for waypoints and relevant navigation state for an actor's current goal.
    Actual navigation logic happens in navigation_system.
    """
    def __init__(self, actor, waypoints: list):
        self.actor = actor
        self.goal_tile_center = None
        self.goal_center_reached = False
        self.waypoints = waypoints
        self.initial_route_planned = False
        self.blocked = False
        self.failed = False


    def reset(self):
        """Resets navigator state."""
        self.goal_tile_center = None
        self.goal_center_reached = False
        self.waypoints = []
        self.initial_route_planned = False
        self.blocked = False
        self.failed = False