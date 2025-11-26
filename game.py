from direct.showbase.ShowBase import ShowBase
from direct.task import Task
from panda3d.core import WindowProperties, CollisionBox, CollisionSphere, CollisionTraverser, CollisionHandlerPusher, Point3, CollisionNode, Vec4, DirectionalLight, PointLight, Vec3
from direct.gui.DirectGui import DirectButton, DirectFrame
from direct.gui.OnscreenText import OnscreenText
from random import randint
import time

class Game(ShowBase):
    def __init__(self):
        ShowBase.__init__(self)

        self.menu_open = True
        self.game_started = False
        self.start_timer = None
        self.enemy_spawned = False
        self.caught_text = None
        self.timer_text = None
        self.bomb_text = None
        self.spawn_time = None

        self.player = CollisionSphere(0,0,0,4)
        self.player_node = CollisionNode("camera")
        self.player_node.addSolid(self.player)
        self.player_nd = base.camera.attachNewNode(self.player_node)

        self.map = loader.loadModel('models/city/scene.gltf')
        self.map.reparentTo(render)
        self.map.setPos(400,400,-170)
        self.map.setScale(0.1)

        sun = DirectionalLight('sun')
        sun.setColor(Vec4(0.5, 0.5, 0.5, 1))
        sun_np = render.attachNewNode(sun)
        sun_np.setHpr(20, -70, 0)
        render.setLight(sun_np)

        lamp = PointLight('lamp')
        lamp.setColor(Vec4(10, 10, 10, 1))
        lamp_np = self.camera.attachNewNode(lamp)
        lamp_np.setPos(0, 0, 0)
        render.setLight(lamp_np)
        lamp.setAttenuation((1, 0.08, 0))

        self.bombs = 0
        self.item_in_hand = 0

        self.player_speed = 120
        self.enemy_speed = 70

        self.is_jumping = False
        self.vertical_speed = 0
        self.gravity = -60
        self.jump_force = 30
        self.ground_z = 0

        self.enemies = []
        self.items = []
        self.boxes = []
        self.bomb_list = []

        self.disableMouse()
        self.camera_angle_h = 0
        self.camera_angle_v = 0
        self.center_mouse()

        self.keys = {"w":False,"s":False,"a":False,"d":False,"e":False,"shift":False}
        for k in self.keys:
            self.accept(k, self.set_key, [k,True])
            self.accept(k+"-up", self.set_key, [k,False])
        self.accept("escape", self.toggle_pause)
        self.accept("e", self.attack)
        self.accept("space", self.do_jump)

        self.sprint_multiplier = 2.0
        self.boost_active = False
        self.boost_multiplier = 3.0
        self.boost_duration = 5
        self.boost_end_time = 0

        base.cTrav = CollisionTraverser()
        self.pusher = CollisionHandlerPusher()
        self.pusher.addCollider(self.player_nd, base.camera)
        base.cTrav.addCollider(self.player_nd, self.pusher)
        self.pusher.addInPattern("%fn-into-%in")
        self.accept("camera-into-enemy", self.on_collide)

        self.start_menu = DirectFrame(frameColor=(0,0,0,0.8), frameSize=(-0.5,0.5,-0.5,0.5))
        DirectButton(text="START GAME", scale=0.07, pos=(0,0,0.2), parent=self.start_menu, command=self.start_game)
        DirectButton(text="QUIT", scale=0.07, pos=(0,0,-0.2), parent=self.start_menu, command=exit)

        self.pause_menu = DirectFrame(frameColor=(0,0,0,0.7), frameSize=(-0.4,0.4,-0.3,0.3))
        DirectButton(text="CONTINUE", scale=0.08, pos=(0,0,0.1), parent=self.pause_menu, command=self.resume_game)
        DirectButton(text="QUIT", scale=0.08, pos=(0,0,-0.1), parent=self.pause_menu, command=exit)
        self.pause_menu.hide()

        self.victory_menu = DirectFrame(frameColor=(0,0,0,0.8), frameSize=(-0.6,0.6,-0.4,0.4))
        DirectButton(text="PLAY AGAIN", scale=0.1, pos=(0,0,0.1), parent=self.victory_menu, command=self.reset_game)
        DirectButton(text="QUIT", scale=0.1, pos=(0,0,-0.1), parent=self.victory_menu, command=exit)
        self.victory_menu.hide()

        self.taskMgr.add(self.update,"UpdateTask")
        self.taskMgr.add(self.mouse_update,"MouseTask")
        self.taskMgr.add(self.collect_box,"CollectBlocks")
        self.taskMgr.add(self.timer_update,"TimerTask")
        self.taskMgr.add(self.update_blocks, "UpdateBlocksTask")

    def start_game(self):
        self.start_menu.hide()
        self.menu_open = False
        self.game_started = True
        self.start_timer = time.time()
        self.spawn_time = time.time()
        props = WindowProperties()
        props.setCursorHidden(True)
        self.win.requestProperties(props)
        self.add_lucky_blocks()
        self.update_bomb_text()

    def resume_game(self):
        self.pause_menu.hide()
        self.menu_open = False
        self.game_started = True
        props = WindowProperties()
        props.setCursorHidden(True)
        self.win.requestProperties(props)

    def toggle_pause(self):
        if not self.start_timer:
            return
        if self.menu_open:
            self.resume_game()
        else:
            self.pause_menu.show()
            self.menu_open = True
            self.game_started = False
            props = WindowProperties()
            props.setCursorHidden(False)
            self.win.requestProperties(props)

    def victory(self):
        self.game_started = False
        self.menu_open = True
        self.victory_menu.show()
        props = WindowProperties()
        props.setCursorHidden(False)
        self.win.requestProperties(props)

    def reset_game(self):
        self.victory_menu.hide()

        base.camera.setPos(0,0,0)
        base.camera.setHpr(0,0,0)

        for enemy in self.enemies:
            if not enemy.isEmpty():
                enemy.removeNode()
        self.enemies.clear()

        if self.caught_text:
            self.caught_text.removeNode()
            self.caught_text=None
        if self.timer_text:
            self.timer_text.removeNode()
            self.timer_text=None
        if self.bomb_text:
            self.bomb_text.removeNode()
            self.bomb_text=None

        for b in self.boxes:
            if not b.isEmpty():
                b.removeNode()
        self.boxes.clear()

        for b in self.bomb_list:
            if not b.isEmpty():
                b.removeNode()
        self.bomb_list.clear()

        self.bombs = 0
        self.item_in_hand = 0
        self.enemy_spawned = False
        self.boost_active = False

        props = WindowProperties()
        props.setCursorHidden(False)
        self.win.requestProperties(props)

        self.menu_open = True
        self.game_started = False
        self.start_timer = None
        self.start_menu.show()

    def make_enemy(self):
        enemy = loader.loadModel("models/panda.egg")
        enemy.reparentTo(render)
        enemy.setScale(1)
        enemy.setPos(randint(-10000,10000),randint(-10000,10000),0)
        min_pt,max_pt = enemy.getTightBounds()
        col = enemy.attachNewNode(CollisionNode("enemy"))
        col.node().addSolid(CollisionBox(min_pt,max_pt))
        col.setPythonTag("model", enemy)
        return enemy

    def attack(self):
        if self.bombs > 0:
            self.throw_bomb()
            self.bombs -= 1
            self.update_bomb_text()

    def throw_bomb(self):
        bomb = loader.loadModel("models/cube/scene.gltf")
        bomb.reparentTo(render)
        bomb.setScale(2)
        bomb.setPos(self.camera.getPos())

        # Track bombs
        self.items.append(bomb)

        forward_speed = 50
        up_speed = 40
        down_speed = 40
        max_height = 20
        going_up = True

        forward_vec = render.getRelativeVector(self.camera, Vec3(0, 1, 0))
        forward_vec.normalize()

        def create_explosion(pos):

            for enemy in self.enemies[:]:
                if enemy.isEmpty(): continue
                if (enemy.getPos() - pos).length() <= 50:
                    enemy.removeNode()
                    self.enemies.remove(enemy)

            def remove_explosion(task):
                return task.done

            taskMgr.doMethodLater(3, remove_explosion, "remove_explosion_task")

        def move_bomb(task):
            nonlocal going_up
            dt = globalClock.getDt()

            # Forward movement
            bomb.setPos(bomb.getPos() + forward_vec * forward_speed * dt)

            # Vertical arc
            if going_up:
                bomb.setZ(bomb.getZ() + up_speed * dt)
                if bomb.getZ() >= max_height:
                    going_up = False
            else:
                bomb.setZ(bomb.getZ() - down_speed * dt)

                if bomb.getZ() <= 0:
                    pos = bomb.getPos()

                    if bomb in self.items:
                        self.items.remove(bomb)
                    bomb.removeNode()

                    # Create explosion effect
                    create_explosion(pos)

                    return task.done

            return task.cont

        taskMgr.add(move_bomb, "bomb_move_task")

    def update_bomb_text(self):
        if self.bomb_text:
            self.bomb_text.setText(f"Bombs: {self.bombs}")
        else:
            self.bomb_text = OnscreenText(text=f"Bombs: {self.bombs}", pos=(-1.2,0.75), scale=0.07, fg=(1,1,0,1))

    def do_jump(self):
        if not self.is_jumping and self.game_started and not self.menu_open:
            self.is_jumping = True
            self.vertical_speed = self.jump_force

    def on_collide(self, entry):
        collider = entry.getIntoNodePath()
        if self.caught_text is None:
            self.caught_text = OnscreenText(text="YOU GOT CAUGHT!", pos=(0,0.2), scale=0.15, fg=(1,0,0,1), bg=(0,0,0,0.6))
            self.game_started = False
            def reset_after(task):
                if self.caught_text:
                    self.caught_text.removeNode()
                    self.caught_text=None
                self.reset_game()
                return task.done
            taskMgr.doMethodLater(2, reset_after, "reset_after_caught")

    def set_key(self,key,val):
        self.keys[key]=val

    def center_mouse(self):
        self.win.movePointer(0,int(self.win.getXSize()/2), int(self.win.getYSize()/2))

    def mouse_update(self,task):
        if not self.game_started or self.menu_open:
            return Task.cont
        if self.mouseWatcherNode.hasMouse():
            x = self.win.getPointer(0).getX()
            y = self.win.getPointer(0).getY()
            cx = self.win.getXSize()/2
            cy = self.win.getYSize()/2
            self.camera_angle_h -= (x-cx)*0.2
            self.camera_angle_v += (y-cy)*0.2
            self.camera_angle_v = max(-75,min(75,self.camera_angle_v))
            self.center_mouse()
        return Task.cont

    def generate_box(self):
        block = loader.loadModel('models/lucky_block/scene.gltf')
        block.setPos(randint(-10000,10000),randint(-10000,10000),0)
        block.setScale(5)
        block.reparentTo(render)
        self.boxes.append(block)

    def add_lucky_blocks(self):
        for I in range(1000):
            self.generate_box()

    def collect_box(self, task):
        if not self.game_started or self.menu_open:
            return Task.cont
        p = self.camera.getPos(render)
        for block in self.boxes[:]:
            if (p - block.getPos(render)).length() < 5:
                block.removeNode()
                self.boxes.remove(block)
                bonus = randint(0, 1)
                if bonus == 0:
                    self.bombs += 1
                    self.update_bomb_text()
                else:
                    self.boost_active = True
                    self.boost_end_time = time.time() + self.boost_duration
        return Task.cont

    def timer_update(self, task):
        if self.menu_open or self.start_timer is None:
            return Task.cont
        if self.game_started:
            elapsed = int(time.time()-self.start_timer)
            if not self.timer_text:
                self.timer_text = OnscreenText(text=f"Time: {elapsed}", pos=(-1.2,0.85), scale=0.07, fg=(1,1,1,1))
            else:
                self.timer_text.setText(f"Time: {elapsed}")
            if elapsed>=60:
                self.victory()
        return Task.cont

    def update_blocks(self, task):
        if self.game_started and not self.menu_open:
            if len(self.boxes)<10:
                self.add_lucky_blocks()
        return Task.cont

    def update(self, task):
        if not self.game_started or self.menu_open:
            return Task.cont
        dt = globalClock.getDt()

        if not self.enemy_spawned and time.time() - self.spawn_time >= 5:
            for _ in range(100):
                self.enemies.append(self.make_enemy())
            self.enemy_spawned = True

        speed = self.player_speed
        if self.keys["shift"]:
            speed *= self.sprint_multiplier
        if self.boost_active:
            speed *= self.boost_multiplier
            if time.time() >= self.boost_end_time:
                self.boost_active = False

        move_vec = Point3(0,0,0)
        if self.keys["w"]: move_vec += Point3(0,speed*dt,0)
        if self.keys["s"]: move_vec += Point3(0,-speed*dt,0)
        if self.keys["a"]: move_vec += Point3(-speed*dt,0,0)
        if self.keys["d"]: move_vec += Point3(speed*dt,0,0)
        self.camera.setPos(self.camera, move_vec)
        self.camera.setH(self.camera_angle_h)
        self.camera.setP(-self.camera_angle_v)

        if self.is_jumping:
            self.vertical_speed += self.gravity * dt
            new_z = self.camera.getZ() + self.vertical_speed * dt
            if new_z <= self.ground_z:
                new_z = self.ground_z
                self.vertical_speed = 0
                self.is_jumping = False
            self.camera.setZ(new_z)
        else:
            self.camera.setZ(self.ground_z)

        self.player_nd.setPos(self.camera.getPos())

        for enemy in self.enemies:
            try:
                playerpos = self.camera.getPos()
                enemyPos = enemy.getPos()
                distance = (playerpos - enemyPos).length()
                if distance <= 5:
                    self.reset_game()
                predicted_pos = self.camera.getPos() + (render.getRelativeVector(self.camera, (0, 1, 0)) * 10)
                direction = predicted_pos - enemy.getPos()
                direction.setZ(0)
                if direction.length() != 0:
                    direction.normalize()
                enemy.setPos(enemy.getPos() + direction * self.enemy_speed * dt)
                enemy.lookAt(self.camera)
            except:
                break

        return Task.cont

base = Game()
base.enableParticles()
base.run()
