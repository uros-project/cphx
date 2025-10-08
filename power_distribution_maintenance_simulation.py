"""
配电检修协同过程仿真模型
使用Salabim模拟从检修策略制定到工单办结的完整流程
"""

import salabim as sim
import random
import numpy as np
from dataclasses import dataclass
from typing import List, Dict, Optional
from enum import Enum

# 定义检修状态枚举
class MaintenanceStatus(Enum):
    STRATEGY_PLANNING = "策略制定"
    TASK_GENERATION = "任务生成"
    PLAN_GENERATION = "计划生成"
    WORK_ORDER_DISPATCH = "工单派发"
    WORK_ORDER_PROCESSING = "工单处理"
    WORK_ORDER_COMPLETION = "工单办结"

# 定义人员角色
class PersonnelRole(Enum):
    STRATEGY_MANAGER = "检修策略管理人员"
    PLAN_AUDITOR = "检修计划审核人员"
    TEAM_LEADER = "检修班组长"
    WORKER = "检修作业人员"
    TICKET_MANAGER = "两票管理人员"

# 定义智能设备类型
class SmartDevice(Enum):
    ROBOT = "机器人"
    DRONE = "无人机"
    MOBILE_TERMINAL = "移动终端"
    SENSOR = "传感器"

# 定义配电设备类型
class PowerEquipment(Enum):
    TRANSFORMER = "变压器"
    SWITCH_GEAR = "开关柜"
    CABLE = "电缆"
    DISTRIBUTION_BOX = "配电箱"

@dataclass
class PowerEquipmentInfo:
    """配电设备信息"""
    equipment_id: str
    equipment_type: PowerEquipment
    location: tuple  # (x, y) 坐标
    status: str = "正常"  # 正常、故障、检修中
    capacity: float = 1000.0  # 容量(kVA)
    installation_date: str = "2020-01-01"

# 定义检修任务类型
class TaskType(Enum):
    CONSTRUCTION = "工程建设类"
    STATUS_MAINTENANCE = "状态检修类"
    ACCOMPANYING_STOP = "陪停类"

@dataclass
class MaintenanceTask:
    """检修任务"""
    task_id: str
    task_type: TaskType
    priority: int
    estimated_duration: float
    required_devices: List[SmartDevice]
    required_personnel: List[PersonnelRole]
    target_equipment: PowerEquipmentInfo  # 目标配电设备
    status: MaintenanceStatus = MaintenanceStatus.STRATEGY_PLANNING

@dataclass
class WorkOrder:
    """检修工单"""
    order_id: str
    task: MaintenanceTask
    assigned_team: str
    start_time: Optional[float] = None
    end_time: Optional[float] = None
    status: MaintenanceStatus = MaintenanceStatus.WORK_ORDER_DISPATCH

class MaintenanceStrategyManager(sim.Component):
    """检修策略管理人员"""
    
    def setup(self):
        self.role = PersonnelRole.STRATEGY_MANAGER
        self.strategy_quality = random.uniform(0.7, 0.95)  # 策略质量
        
        # 设置动画
        if self.env.animation_enabled:
            self.animate_rect = self.env.AnimateRectangle(spec=(50, 500, 130, 560), text="Strategy", fillcolor="blue")
        
    def process(self):
        while True:
            # 制定检修策略
            yield self.hold(sim.Uniform(2, 4))  # 策略制定时间
            self.env.strategy_quality = self.strategy_quality
            print(f"[{self.env.now():.2f}] {self.role.value}完成检修策略制定，策略质量: {self.strategy_quality:.2f}")
            self.env.event_logger.add_log(f"Strategy completed, quality: {self.strategy_quality:.2f}")
            
            # 策略制定完成时闪烁
            if self.env.animation_enabled:
                yield from self.flash_rectangle()
            
            # 生成检修任务
            yield self.hold(sim.Uniform(1, 3))  # 任务生成时间
            task = self.generate_maintenance_task()
            self.env.task_pool.append(task)
            print(f"[{self.env.now():.2f}] {self.role.value}生成检修任务: {task.task_id}")
            self.env.event_logger.add_log(f"Task generated: {task.task_id} -> {task.target_equipment.equipment_id}")
            
            # 任务生成时闪烁
            if self.env.animation_enabled:
                yield from self.flash_rectangle()
            
            # 任务动画
            if self.env.animation_enabled:
                task_anim = self.env.AnimateRectangle(spec=(100, 350, 160, 380), 
                                                    text=task.task_id)
                self.env.AnimateText(x=100, y=320, text=f"Task Pool: {len(self.env.task_pool)}")
    
    def flash_rectangle(self):
        """矩形闪烁效果"""
        if hasattr(self, 'animate_rect'):
            original_color = "blue"
            flash_color = "yellow"
            
            # 闪烁2秒，每0.2秒切换一次颜色
            for _ in range(10):  # 2秒 / 0.2秒 = 10次
                self.animate_rect.spec = (50, 500, 130, 560)
                self.animate_rect.fillcolor = flash_color
                yield self.hold(0.1)
                self.animate_rect.spec = (50, 500, 130, 560)
                self.animate_rect.fillcolor = original_color
                yield self.hold(0.1)

    def generate_maintenance_task(self) -> MaintenanceTask:
        """生成检修任务"""
        task_types = list(TaskType)
        task_type = random.choice(task_types)
        
        # 随机选择一个目标配电设备
        target_equipment = random.choice(self.env.equipment_manager.equipment_list)
        
        # 根据任务类型确定所需设备和人员
        if task_type == TaskType.CONSTRUCTION:
            devices = [SmartDevice.ROBOT, SmartDevice.MOBILE_TERMINAL]
            personnel = [PersonnelRole.TEAM_LEADER, PersonnelRole.WORKER]
        elif task_type == TaskType.STATUS_MAINTENANCE:
            devices = [SmartDevice.DRONE, SmartDevice.SENSOR, SmartDevice.MOBILE_TERMINAL]
            personnel = [PersonnelRole.TEAM_LEADER, PersonnelRole.WORKER]
        else:  # ACCOMPANYING_STOP
            devices = [SmartDevice.ROBOT, SmartDevice.DRONE, SmartDevice.MOBILE_TERMINAL]
            personnel = [PersonnelRole.TEAM_LEADER, PersonnelRole.WORKER, PersonnelRole.TICKET_MANAGER]
        
        return MaintenanceTask(
            task_id=f"TASK_{len(self.env.task_pool) + 1}",
            task_type=task_type,
            priority=random.randint(1, 5),
            estimated_duration=random.uniform(4, 12),
            required_devices=devices,
            required_personnel=personnel,
            target_equipment=target_equipment
        )

class PlanAuditor(sim.Component):
    """检修计划审核人员"""
    
    def setup(self):
        self.role = PersonnelRole.PLAN_AUDITOR
        self.audit_efficiency = random.uniform(0.8, 0.95)  # 审核效率
        
        # 设置动画
        if self.env.animation_enabled:
            self.animate_rect = self.env.AnimateRectangle(spec=(150, 500, 230, 560), text="Auditor", fillcolor="green")
        
    def process(self):
        while True:
            if self.env.task_pool:
                # 审核检修计划
                yield self.hold(sim.Uniform(1, 2))  # 审核时间
                task = self.env.task_pool.pop(0)
                task.status = MaintenanceStatus.PLAN_GENERATION
                print(f"[{self.env.now():.2f}] {self.role.value}审核通过任务: {task.task_id}")
                self.env.event_logger.add_log(f"Task approved: {task.task_id}")
                
                # 审核完成时闪烁
                if self.env.animation_enabled:
                    yield from self.flash_rectangle()
                
                # 生成工单
                work_order = WorkOrder(
                    order_id=f"WO_{len(self.env.work_orders) + 1}",
                    task=task,
                    assigned_team=f"TEAM_{random.randint(1, 3)}"
                )
                self.env.work_orders.append(work_order)
                print(f"[{self.env.now():.2f}] 生成检修工单: {work_order.order_id}")
                self.env.event_logger.add_log(f"Work order created: {work_order.order_id} -> {work_order.assigned_team}")
                
                # 工单生成时闪烁
                if self.env.animation_enabled:
                    yield from self.flash_rectangle()
                
                # 工单动画
                if self.env.animation_enabled:
                    self.env.AnimateRectangle(spec=(200, 350, 260, 380), 
                                            text=work_order.order_id)
                    self.env.AnimateText(x=200, y=320, text=f"Work Order Pool: {len(self.env.work_orders)}")
            else:
                yield self.hold(1)  # 等待新任务
    
    def flash_rectangle(self):
        """矩形闪烁效果"""
        if hasattr(self, 'animate_rect'):
            original_color = "green"
            flash_color = "yellow"
            
            # 闪烁2秒，每0.2秒切换一次颜色
            for _ in range(10):  # 2秒 / 0.2秒 = 10次
                self.animate_rect.spec = (150, 500, 230, 560)
                self.animate_rect.fillcolor = flash_color
                yield self.hold(0.1)
                self.animate_rect.spec = (150, 500, 230, 560)
                self.animate_rect.fillcolor = original_color
                yield self.hold(0.1)

class TeamLeader(sim.Component):
    """检修班组长"""
    
    def setup(self, team_number):
        self.role = PersonnelRole.TEAM_LEADER
        self.team_id = f"TEAM_{team_number}"
        self.team_efficiency = random.uniform(0.8, 0.95)
        self.current_location = (500 + team_number * 100, 450)  # 班组初始位置（中上）
        
        # 设置动画
        if self.env.animation_enabled:
            x, y = self.current_location
            self.animate_rect = self.env.AnimateRectangle(spec=(x, y, x+60, y+40), 
                                                         text=f"Team{self.team_id.split('_')[1]}", 
                                                         fillcolor="red")
        
    def process(self):
        while True:
            # 查找分配给本组的工单
            assigned_orders = [wo for wo in self.env.work_orders 
                             if wo.assigned_team == self.team_id and wo.status == MaintenanceStatus.WORK_ORDER_DISPATCH]
            
            if assigned_orders:
                work_order = assigned_orders[0]
                work_order.status = MaintenanceStatus.WORK_ORDER_PROCESSING
                work_order.start_time = self.env.now()
                
                print(f"[{self.env.now():.2f}] {self.role.value}({self.team_id})开始处理工单: {work_order.order_id}")
                print(f"[{self.env.now():.2f}] 目标设备: {work_order.task.target_equipment.equipment_id} 位置: {work_order.task.target_equipment.location}")
                self.env.event_logger.add_log(f"{self.team_id} started: {work_order.order_id}")
                
                # 移动到目标设备位置
                yield from self.move_to_equipment(work_order.task.target_equipment)
                
                # 派送智能设备（到达目标位置后派送）
                yield from self.deploy_smart_devices(work_order.task)
                
                # 执行检修作业
                yield self.hold(work_order.task.estimated_duration * self.team_efficiency)
                
                # 移除智能设备
                self.remove_smart_devices()
                
                work_order.end_time = self.env.now()
                work_order.status = MaintenanceStatus.WORK_ORDER_COMPLETION
                print(f"[{self.env.now():.2f}] {self.role.value}({self.team_id})完成工单: {work_order.order_id}")
                self.env.event_logger.add_log(f"{self.team_id} completed: {work_order.order_id}")
                
                # 记录完成时间
                self.env.completed_orders.append(work_order)
                
                # 回到初始位置
                yield from self.return_to_base()
            else:
                yield self.hold(1)  # 等待新工单
    
    def move_to_equipment(self, target_equipment):
        """移动到目标设备位置"""
        target_x, target_y = target_equipment.location
        current_x, current_y = self.current_location
        
        # 计算移动时间（基于距离）
        distance = ((target_x - current_x)**2 + (target_y - current_y)**2)**0.5
        move_time = distance / 200  # 提高移动速度为200像素/时间单位
        
        print(f"[{self.env.now():.2f}] {self.role.value}({self.team_id})移动到设备位置，距离: {distance:.1f}，时间: {move_time:.2f}")
        
        # 动画显示移动过程
        if self.env.animation_enabled:
            steps = int(move_time * 10)  # 分10步移动
            for i in range(steps):
                progress = (i + 1) / steps
                new_x = current_x + (target_x - current_x) * progress
                new_y = current_y + (target_y - current_y) * progress
                # 更新矩形位置
                self.animate_rect.spec = (new_x, new_y, new_x+60, new_y+40)
                yield self.hold(move_time / steps)
        
        self.current_location = (target_x, target_y)
    
    def return_to_base(self):
        """回到初始位置"""
        base_x, base_y = (500 + int(self.team_id.split("_")[1]) * 100, 450)
        current_x, current_y = self.current_location
        
        # 计算移动时间
        distance = ((base_x - current_x)**2 + (base_y - current_y)**2)**0.5
        move_time = distance / 200
        
        print(f"[{self.env.now():.2f}] {self.role.value}({self.team_id})回到初始位置，距离: {distance:.1f}，时间: {move_time:.2f}")
        
        # 动画显示移动过程
        if self.env.animation_enabled:
            steps = int(move_time * 10)
            for i in range(steps):
                progress = (i + 1) / steps
                new_x = current_x + (base_x - current_x) * progress
                new_y = current_y + (base_y - current_y) * progress
                self.animate_rect.spec = (new_x, new_y, new_x+60, new_y+40)
                yield self.hold(move_time / steps)
        
        self.current_location = (base_x, base_y)
    
    def remove_smart_devices(self):
        """移除智能设备"""
        if hasattr(self, 'deployed_devices') and self.deployed_devices:
            print(f"[{self.env.now():.2f}] {self.role.value}({self.team_id})回收智能设备")
            for device_anim in self.deployed_devices:
                if self.env.animation_enabled:
                    device_anim.remove()
            self.deployed_devices = []
    
    def deploy_smart_devices(self, task):
        """派送智能设备"""
        device_animations = []
        for device in task.required_devices:
            if device in [SmartDevice.ROBOT, SmartDevice.DRONE]:
                print(f"[{self.env.now():.2f}] 派送{device.value}到设备位置")
                # 模拟设备移动时间
                yield self.hold(random.uniform(0.5, 2.0))
                
                # 在动画中显示智能设备
                if self.env.animation_enabled:
                    target_x, target_y = task.target_equipment.location
                    device_color = "orange" if device == SmartDevice.ROBOT else "green"
                    device_text = "RO" if device == SmartDevice.ROBOT else "DR"
                    device_anim = self.env.AnimateCircle(radius=8, x=target_x+20, y=target_y+20, 
                                         text=device_text, fillcolor=device_color)
                    device_animations.append(device_anim)
        
        # 存储设备动画对象，用于后续移除
        if hasattr(self, 'deployed_devices'):
            self.deployed_devices.extend(device_animations)
        else:
            self.deployed_devices = device_animations

class SmartDeviceManager(sim.Component):
    """智能设备管理器"""
    
    def setup(self):
        self.device_availability = {
            SmartDevice.ROBOT: 0.9,
            SmartDevice.DRONE: 0.85,
            SmartDevice.MOBILE_TERMINAL: 0.95,
            SmartDevice.SENSOR: 0.98
        }
        
        # 设置动画
        if self.env.animation_enabled:
            self.animate_rect = self.env.AnimateRectangle(spec=(50, 400, 130, 460), text="Devices", fillcolor="gray")
        
    def process(self):
        while True:
            # 检查设备状态
            for device_type, availability in self.device_availability.items():
                if random.random() < (1 - availability):
                    print(f"[{self.env.now():.2f}] {device_type.value}设备故障")
                    self.env.event_logger.add_log(f"{device_type.value} device failure")
                    
                    # 设备故障时闪烁
                    if self.env.animation_enabled:
                        yield from self.flash_rectangle()
                    
                    yield self.hold(sim.Uniform(0.5, 2))  # 设备维修时间
                    print(f"[{self.env.now():.2f}] {device_type.value}设备修复完成")
                    self.env.event_logger.add_log(f"{device_type.value} device repaired")
                    
                    # 设备修复时闪烁
                    if self.env.animation_enabled:
                        yield from self.flash_rectangle()
            
            yield self.hold(1)  # 定期检查设备状态
    
    def flash_rectangle(self):
        """矩形闪烁效果"""
        if hasattr(self, 'animate_rect'):
            original_color = "gray"
            flash_color = "yellow"
            
            # 闪烁2秒，每0.2秒切换一次颜色
            for _ in range(10):  # 2秒 / 0.2秒 = 10次
                self.animate_rect.spec = (50, 400, 130, 460)
                self.animate_rect.fillcolor = flash_color
                yield self.hold(0.1)
                self.animate_rect.spec = (50, 400, 130, 460)
                self.animate_rect.fillcolor = original_color
                yield self.hold(0.1)

class TicketManager(sim.Component):
    """两票管理人员"""
    
    def setup(self):
        self.role = PersonnelRole.TICKET_MANAGER
        self.approval_efficiency = random.uniform(0.85, 0.95)
        
        # 设置动画
        if self.env.animation_enabled:
            self.animate_rect = self.env.AnimateRectangle(spec=(150, 400, 230, 460), text="Tickets", fillcolor="brown")
        
    def process(self):
        while True:
            # 处理两票审批
            if self.env.work_orders:
                processing_orders = [wo for wo in self.env.work_orders 
                                   if wo.status == MaintenanceStatus.WORK_ORDER_PROCESSING]
                
                if processing_orders:
                    yield self.hold(sim.Uniform(0.5, 1.5))  # 审批时间
                    print(f"[{self.env.now():.2f}] {self.role.value}完成两票审批")
                    self.env.event_logger.add_log("Ticket approval completed")
                    
                    # 两票审批完成时闪烁
                    if self.env.animation_enabled:
                        yield from self.flash_rectangle()
            
            yield self.hold(1)  # 定期检查待审批工单
    
    def flash_rectangle(self):
        """矩形闪烁效果"""
        if hasattr(self, 'animate_rect'):
            original_color = "brown"
            flash_color = "yellow"
            
            # 闪烁2秒，每0.2秒切换一次颜色
            for _ in range(10):  # 2秒 / 0.2秒 = 10次
                self.animate_rect.spec = (150, 400, 230, 460)
                self.animate_rect.fillcolor = flash_color
                yield self.hold(0.1)
                self.animate_rect.spec = (150, 400, 230, 460)
                self.animate_rect.fillcolor = original_color
                yield self.hold(0.1)

class PowerEquipmentManager(sim.Component):
    """配电设备管理器"""
    
    def setup(self):
        self.equipment_list = []
        self.create_power_equipment()
        
    def create_power_equipment(self):
        """创建配电设备"""
        # 创建12个变压器，分布在整个界面中下区域，间距更大
        base_locations = [
            # 外围设备
            (60, 80), (180, 80), (300, 80), (420, 80),
            (60, 200), (180, 200), (300, 200), (420, 200),
            # 中心区域设备
            (120, 140), (240, 140), (360, 140),
            (120, 260)
        ]
        
        # 为每个位置添加随机偏移，让设备更分散
        transformer_locations = []
        for i, (x, y) in enumerate(base_locations):
            # 外围设备使用更大的随机偏移
            if i < 8:
                random_x = x + random.randint(-60, 60)
                random_y = y + random.randint(-60, 60)
                random_x = max(20, min(480, random_x))
                random_y = max(40, min(340, random_y))
            else:
                # 中心设备使用较小的随机偏移，保持在中心区域
                random_x = x + random.randint(-30, 30)
                random_y = y + random.randint(-30, 30)
                random_x = max(80, min(420, random_x))
                random_y = max(100, min(300, random_y))
            transformer_locations.append((random_x, random_y))
        
        for i, (x, y) in enumerate(transformer_locations):
            equipment = PowerEquipmentInfo(
                equipment_id=f"TRANSFORMER_{i+1}",
                equipment_type=PowerEquipment.TRANSFORMER,
                location=(x, y),
                capacity=random.uniform(500, 2000)
            )
            self.equipment_list.append(equipment)
            
            # 在动画中显示变压器
            if self.env.animation_enabled:
                self.env.AnimateCircle(radius=15, x=x, y=y, 
                                     text=f"T{i+1}", fillcolor="blue")
    
    def get_equipment_by_id(self, equipment_id):
        """根据ID获取设备"""
        for equipment in self.equipment_list:
            if equipment.equipment_id == equipment_id:
                return equipment
        return None

class EventLogger(sim.Component):
    """事件日志记录器"""
    
    def setup(self):
        self.log_entries = []
        self.max_entries = 10  # 最多显示10条日志
        self.console_x = 700
        self.console_y = 100
        self.console_width = 280
        self.console_height = 300
        
        # 创建控制台背景
        if self.env.animation_enabled:
            self.console_bg = self.env.AnimateRectangle(
                spec=(self.console_x, self.console_y, 
                      self.console_x + self.console_width, 
                      self.console_y + self.console_height),
                text="", fillcolor="gray", linecolor="black"
            )
            
            # 控制台标题
            self.env.AnimateText(x=self.console_x + 10, y=self.console_y + self.console_height - 20, 
                               text="Event Console", text_anchor="nw", fontsize=12, 
                               textcolor="black")
    
    def add_log(self, message):
        """添加日志条目"""
        timestamp = f"[{self.env.now():.2f}]"
        # 确保消息是纯英文，避免乱码
        clean_message = str(message).encode('ascii', 'ignore').decode('ascii')
        log_entry = f"{timestamp} {clean_message}"
        self.log_entries.append(log_entry)
        
        # 保持最多15条日志
        if len(self.log_entries) > self.max_entries:
            self.log_entries.pop(0)
        
        # 更新控制台显示
        if self.env.animation_enabled:
            self.update_console_display()
    
    def update_console_display(self):
        """更新控制台显示"""
        # 清除旧的文本
        if hasattr(self, 'log_texts'):
            for text_obj in self.log_texts:
                text_obj.remove()
        
        # 显示最新的日志条目
        self.log_texts = []
        for i, log_entry in enumerate(self.log_entries[-self.max_entries:]):
            y_pos = self.console_y + self.console_height - 40 - (i * 25)
            if y_pos > self.console_y + 20:  # 确保在控制台范围内
                text_obj = self.env.AnimateText(
                    x=self.console_x + 10, y=y_pos,
                    text=log_entry, text_anchor="nw", fontsize=9,
                    textcolor="black"
                )
                self.log_texts.append(text_obj)

class MaintenanceSimulation:
    """配电检修协同仿真主类"""
    
    def __init__(self, simulation_time=100, animation=True):
        self.simulation_time = simulation_time
        self.animation = animation
        self.env = sim.Environment()
        self.env.task_pool = []
        self.env.work_orders = []
        self.env.completed_orders = []
        self.env.strategy_quality = 0.8
        self.env.equipment_manager = None
        self.env.event_logger = None
        
    def setup_simulation(self):
        """设置仿真环境"""
        # 设置动画环境
        if self.animation:
            self.env.animate(True)
            self.env.animation_enabled = True
            # 设置更大的画布
            self.env.width(1000)
            self.env.height(600)
            self.env.background_color("lightgray")
            
            self.env.AnimateText(x=50, y=590, text="Power Distribution Maintenance Simulation", 
                                text_anchor="nw", fontsize=16)
            self.env.AnimateText(x=50, y=530, text="Time: 0.00", text_anchor="nw", 
                                fontsize=12)
            # self.env.AnimateText(x=50, y=510, text="Blue Circles: Transformers", text_anchor="nw", 
            #                     fontsize=10)
            # self.env.AnimateText(x=50, y=490, text="Red Rectangles: Maintenance Teams (Top Right)", text_anchor="nw", 
            #                     fontsize=10)
            # self.env.AnimateText(x=50, y=470, text="Orange/Green Circles: Smart Devices", text_anchor="nw", 
            #                     fontsize=10)
            # self.env.AnimateText(x=50, y=450, text="Blue: Strategy, Green: Auditor (Top Left)", text_anchor="nw", 
            #                     fontsize=10)
            # self.env.AnimateText(x=50, y=430, text="Gray: Devices, Brown: Tickets (Top Left)", text_anchor="nw", 
            #                     fontsize=10)
        else:
            self.env.animation_enabled = False
        
        # 创建配电设备管理器
        self.env.equipment_manager = PowerEquipmentManager()
        
        # 创建事件日志记录器
        self.env.event_logger = EventLogger()
        
        # 创建人员组件
        MaintenanceStrategyManager()
        PlanAuditor()
        TeamLeader(team_number=1)
        TeamLeader(team_number=2)  # 多个班组
        TeamLeader(team_number=3)
        TicketManager()
        
        # 创建设备管理器
        SmartDeviceManager()
        
        # 设置监控（简化版本）
        pass
        
    def run_simulation(self):
        """运行仿真"""
        self.setup_simulation()
        self.env.run(till=self.simulation_time)
        self.print_results()
        
    def print_results(self):
        """打印仿真结果"""
        print("\n" + "="*50)
        print("配电检修协同仿真结果")
        print("="*50)
        
        print(f"仿真时间: {self.simulation_time}")
        print(f"生成任务数: {len(self.env.task_pool) + len(self.env.work_orders) + len(self.env.completed_orders)}")
        print(f"完成任务数: {len(self.env.completed_orders)}")
        
        if self.env.completed_orders:
            avg_completion_time = np.mean([wo.end_time - wo.start_time for wo in self.env.completed_orders])
            print(f"平均完成时间: {avg_completion_time:.2f}")
            
            # 按任务类型统计
            task_type_stats = {}
            for wo in self.env.completed_orders:
                task_type = wo.task.task_type.value
                task_type_stats[task_type] = task_type_stats.get(task_type, 0) + 1
            
            print("\n任务类型统计:")
            for task_type, count in task_type_stats.items():
                print(f"  {task_type}: {count}个")

def main():
    """主函数"""
    print("开始配电检修协同过程仿真...")
    
    # 设置yieldless模式
    sim.yieldless(False)
    
    # 创建仿真实例（带动画）
    simulation = MaintenanceSimulation(simulation_time=float('inf'), animation=True)
    
    # 运行仿真
    simulation.run_simulation()

if __name__ == "__main__":
    main()
