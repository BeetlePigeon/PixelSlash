from action_states import Idle, Walk


def action_state_system(world):
    for actor in world.actor:
        state = world.action_state[actor]
        if world.walk_controller[actor].enabled:
            state.request_transition(world, actor, Walk())
        else:
            state.request_transition(world, actor, Idle())