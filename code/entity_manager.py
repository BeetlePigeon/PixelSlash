class EntityManager:
    def __init__(self):
        self.next_id = 1


    def create(self):
        eid = self.next_id
        self.next_id += 1
        return eid