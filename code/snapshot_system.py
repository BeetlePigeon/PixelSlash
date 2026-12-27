def snapshot_system(world):
    """Updates transform entities previous positions for rendering sprites at interpolated positions."""
    for transform in world.transform.values():
        transform.prev_cpos = transform.cpos