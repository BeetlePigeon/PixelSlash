def action_state_system(world):
    """Runs each actor's action_state update logic."""
    for actor, action_state in world.action_state.items():
        action_state.state.update(world, actor)