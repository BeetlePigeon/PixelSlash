from goal_utils import clear_goal


class EntityManager:
    def __init__(self):
        self.next_id = 1
        self.dead = set()


    def create(self):
        eid = self.next_id
        self.next_id += 1
        return eid


    def destroy(self, eid):
        self.dead.add(eid)


    def cleanup(self, world):
        if not self.dead:
            return

        for actor, goal in list(world.goal.items()):
            if goal.target and goal.target in self.dead:
                clear_goal(world, actor)
        for eid in self.dead:
            world.delete_entity(eid)
        self.dead.clear()