def action_state_system(world):
    """Runs each actor's action_state update logic."""
    for actor in world.actor:
        action_state = world.action_state[actor]
        action_state.state.update(world, actor)