from direct.showbase.ShowBase import ShowBase
from direct.task import Task
from panda3d.physics import ActorNode
from panda3d.physics import PhysicalNode
from panda3d.core import WindowProperties, CollisionBox, CollisionNode, CollisionSphere, CollisionTraverser, CollisionHandlerPusher, NodePath

class Game(ShowBase):
    def __init__(self):
        ShowBase.__init__(self)


        self.player = CollisionSphere(0, 0, 0, 1)
        self.player_node = CollisionNode('camera')
        self.player_node.addSolid(self.player)
        self.player_nd = base.camera.attachNewNode(self.player_node)

        self.map = loader.loadModel('models/forest/scene.gltf')
        self.map.reparentTo(render)
        self.map.setPos(0,0,-5)
        self.map.setScale(10)

        self.enemy_start_x = 0

        self.enemy_almount = 2
        self.enemies = []

        for i in range(self.enemy_almount):
            self.enemies.append(self.make_enemy())

        self.disableMouse()
        self.camera_angle_h = 0

        props = WindowProperties()
        props.setCursorHidden(True)
        self.win.requestProperties(props)

        self.center_mouse()

        self.keys = {"w": False, "s": False, "a": False, "d": False}
        for key in self.keys.keys():
            self.accept(key, self.set_key, [key, True])
            self.accept(f"{key}-up", self.set_key, [key, False])

        self.accept("escape", exit)
        self.accept("mouse1", self.attack)

        self.taskMgr.add(self.update, "UpdateTask")
        self.taskMgr.add(self.mouse_update, "MouseTask")

        # COLLISION
        base.cTrav = CollisionTraverser()
        self.pusher = CollisionHandlerPusher()
        self.pusher.addCollider(self.player_nd, base.camera)
        base.cTrav.addCollider(self.player_nd, self.pusher)

        self.pusher.addInPattern('%fn-into-%in')
        self.accept('camera-into-enemy', self.on_collide)

    def make_enemy(self):
        node = NodePath("PhysicsNode")
        node.reparentTo(render)
        an = ActorNode("enemy-physics")
        anp = node.attachNewNode(an)
        base.physicsMgr.attachPhysicalNode(an)
        enemy = loader.loadModel("models/cube/scene.gltf")
        enemy.reparentTo(anp)

        min_pt, max_pt = enemy.getTightBounds()
        enemy.setPos(self.enemy_start_x, 20, 0)
        enemy.setScale(1)

        enemyNode = CollisionNode("enemy")
        enemyNode.addSolid(CollisionBox(min_pt, max_pt))
        collider = enemy.attachNewNode(enemyNode)
        collider.setPythonTag("model", enemy)
        collider.show()

        self.enemy_start_x += 5
        return enemy

    def attack(self):
        if hasattr(self, "hit_enemy"):
            self.hit_enemy.setColor(1, 0, 0, 1)

    def on_collide(self, entry):
        collider = entry.getIntoNodePath()
        self.hit_enemy = collider.getPythonTag("model")

    def set_key(self, key, value):
        self.keys[key] = value

    def center_mouse(self):
        self.win.movePointer(0, int(self.win.getXSize() / 2), int(self.win.getYSize() / 2))

    def mouse_update(self, task):
        if self.mouseWatcherNode.hasMouse():
            x = self.win.getPointer(0).getX()
            center_x = self.win.getXSize() / 2
            self.camera_angle_h -= (x - center_x) * 0.2
            self.center_mouse()
        return Task.cont

    def update(self, task):
        speed = 0.5
        self.camera.setH(self.camera_angle_h)
        if self.keys["w"]: self.camera.setY(self.camera, speed)
        if self.keys["s"]: self.camera.setY(self.camera, -speed)
        if self.keys["a"]: self.camera.setX(self.camera, -speed)
        if self.keys["d"]: self.camera.setX(self.camera, speed)
        return Task.cont


base = Game()
base.enableParticles()
base.run()
