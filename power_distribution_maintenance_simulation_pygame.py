#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
配电检修协同过程仿真模型 - Pygame版本
使用Pygame重写的可视化配电检修协同仿真
"""

import pygame
import random
import math
import time
import threading
from enum import Enum
from dataclasses import dataclass
from typing import List, Optional, Tuple
import queue

# 初始化Pygame
pygame.init()

# 颜色定义
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GRAY = (128, 128, 128)
LIGHT_GRAY = (200, 200, 200)
RED = (255, 0, 0)
GREEN = (0, 255, 0)
BLUE = (0, 0, 255)
YELLOW = (255, 255, 0)
ORANGE = (255, 165, 0)
BROWN = (139, 69, 19)
PURPLE = (128, 0, 128)

# 界面设置
WINDOW_WIDTH = 1000
WINDOW_HEIGHT = 600
FPS = 60

class MaintenanceStatus(Enum):
    STRATEGY_PLANNING = "策略制定"
    TASK_GENERATION = "任务生成"
    PLAN_GENERATION = "计划生成"
    WORK_ORDER_DISPATCH = "工单派发"
    WORK_ORDER_PROCESSING = "工单处理"
    WORK_ORDER_COMPLETION = "工单办结"

class PersonnelRole(Enum):
    STRATEGY_MANAGER = "检修策略管理人员"
    PLAN_AUDITOR = "检修计划审核人员"
    TEAM_LEADER = "检修班组长"
    TICKET_MANAGER = "两票管理人员"

class SmartDevice(Enum):
    ROBOT = "机器人"
    DRONE = "无人机"
    MOBILE_TERMINAL = "移动终端"
    SENSOR = "传感器"

class PowerEquipment(Enum):
    TRANSFORMER = "变压器"

class TaskType(Enum):
    CONSTRUCTION = "工程建设类"
    STATUS_MAINTENANCE = "状态检修类"
    ACCOMPANYING_STOP = "陪停类"

@dataclass
class PowerEquipmentInfo:
    equipment_id: str
    equipment_type: PowerEquipment
    location: Tuple[int, int]
    capacity: float

@dataclass
class MaintenanceTask:
    task_id: str
    task_type: TaskType
    priority: int
    estimated_duration: float
    required_devices: List[SmartDevice]
    required_personnel: List[PersonnelRole]
    target_equipment: PowerEquipmentInfo
    status: MaintenanceStatus = MaintenanceStatus.STRATEGY_PLANNING

@dataclass
class WorkOrder:
    order_id: str
    task: MaintenanceTask
    assigned_team: str
    start_time: Optional[float] = None
    end_time: Optional[float] = None
    status: MaintenanceStatus = MaintenanceStatus.WORK_ORDER_DISPATCH

class SimulationState:
    def __init__(self):
        self.time = 0.0
        self.task_pool = []
        self.work_orders = []
        self.completed_orders = []
        self.strategy_quality = 0.8
        self.equipment_list = []
        self.event_log = []
        self.max_log_entries = 10
        
        # 人员状态
        self.strategy_manager_active = False
        self.auditor_active = False
        self.ticket_manager_active = False
        self.teams = {
            'TEAM_1': {'position': (500, 450), 'active': False, 'target': None},
            'TEAM_2': {'position': (600, 450), 'active': False, 'target': None},
            'TEAM_3': {'position': (700, 450), 'active': False, 'target': None}
        }
        
        # 设备状态
        self.device_status = {
            SmartDevice.ROBOT: True,
            SmartDevice.DRONE: True,
            SmartDevice.MOBILE_TERMINAL: True,
            SmartDevice.SENSOR: True
        }
        
        # 闪烁状态
        self.flash_states = {
            'strategy': False,
            'auditor': False,
            'devices': False,
            'tickets': False
        }
        self.flash_timers = {
            'strategy': 0,
            'auditor': 0,
            'devices': 0,
            'tickets': 0
        }

class PowerDistributionSimulation:
    def __init__(self):
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption("配电检修协同过程仿真")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 24)
        self.small_font = pygame.font.Font(None, 18)
        self.running = True
        
        self.state = SimulationState()
        self.create_equipment()
        
        # 事件队列
        self.event_queue = queue.Queue()
        
        # 启动仿真线程
        self.simulation_thread = threading.Thread(target=self.run_simulation_logic)
        self.simulation_thread.daemon = True
        self.simulation_thread.start()
    
    def create_equipment(self):
        """创建配电设备"""
        base_locations = [
            (60, 80), (180, 80), (300, 80), (420, 80),
            (60, 200), (180, 200), (300, 200), (420, 200),
            (120, 140), (240, 140), (360, 140), (120, 260)
        ]
        
        for i, (x, y) in enumerate(base_locations):
            if i < 8:
                random_x = x + random.randint(-60, 60)
                random_y = y + random.randint(-60, 60)
                random_x = max(20, min(480, random_x))
                random_y = max(40, min(340, random_y))
            else:
                random_x = x + random.randint(-30, 30)
                random_y = y + random.randint(-30, 30)
                random_x = max(80, min(420, random_x))
                random_y = max(100, min(300, random_y))
            
            equipment = PowerEquipmentInfo(
                equipment_id=f"TRANSFORMER_{i+1}",
                equipment_type=PowerEquipment.TRANSFORMER,
                location=(random_x, random_y),
                capacity=random.uniform(500, 2000)
            )
            self.state.equipment_list.append(equipment)
    
    def add_log(self, message):
        """添加日志条目"""
        timestamp = f"[{self.state.time:.2f}]"
        log_entry = f"{timestamp} {message}"
        self.state.event_log.append(log_entry)
        
        if len(self.state.event_log) > self.state.max_log_entries:
            self.state.event_log.pop(0)
    
    def run_simulation_logic(self):
        """运行仿真逻辑"""
        while self.running:
            try:
                # 策略管理
                if random.random() < 0.1:  # 10%概率生成策略
                    self.state.strategy_manager_active = True
                    self.state.strategy_quality = random.uniform(0.7, 0.95)
                    self.add_log(f"Strategy completed, quality: {self.state.strategy_quality:.2f}")
                    self.state.flash_states['strategy'] = True
                    self.state.flash_timers['strategy'] = 2.0
                    
                    # 生成任务
                    if random.random() < 0.8:
                        task = self.generate_task()
                        self.state.task_pool.append(task)
                        self.add_log(f"Task generated: {task.task_id} -> {task.target_equipment.equipment_id}")
                        self.state.flash_states['strategy'] = True
                        self.state.flash_timers['strategy'] = 2.0
                
                # 计划审核
                if self.state.task_pool and random.random() < 0.15:
                    self.state.auditor_active = True
                    task = self.state.task_pool.pop(0)
                    self.add_log(f"Task approved: {task.task_id}")
                    self.state.flash_states['auditor'] = True
                    self.state.flash_timers['auditor'] = 2.0
                    
                    # 生成工单
                    work_order = WorkOrder(
                        order_id=f"WO_{len(self.state.work_orders) + 1}",
                        task=task,
                        assigned_team=f"TEAM_{random.randint(1, 3)}"
                    )
                    self.state.work_orders.append(work_order)
                    self.add_log(f"Work order created: {work_order.order_id} -> {work_order.assigned_team}")
                    self.state.flash_states['auditor'] = True
                    self.state.flash_timers['auditor'] = 2.0
                
                # 团队处理工单
                for team_id, team_data in self.state.teams.items():
                    if not team_data['active'] and self.state.work_orders:
                        assigned_orders = [wo for wo in self.state.work_orders 
                                         if wo.assigned_team == team_id and wo.status == MaintenanceStatus.WORK_ORDER_DISPATCH]
                        if assigned_orders:
                            work_order = assigned_orders[0]
                            work_order.status = MaintenanceStatus.WORK_ORDER_PROCESSING
                            work_order.start_time = self.state.time
                            team_data['active'] = True
                            team_data['target'] = work_order.task.target_equipment
                            self.add_log(f"{team_id} started: {work_order.order_id}")
                
                # 两票管理
                if random.random() < 0.2:
                    self.state.ticket_manager_active = True
                    self.add_log("Ticket approval completed")
                    self.state.flash_states['tickets'] = True
                    self.state.flash_timers['tickets'] = 2.0
                
                # 设备故障
                for device_type in self.state.device_status:
                    if random.random() < 0.05:  # 5%概率故障
                        if self.state.device_status[device_type]:
                            self.state.device_status[device_type] = False
                            self.add_log(f"{device_type.value} device failure")
                            self.state.flash_states['devices'] = True
                            self.state.flash_timers['devices'] = 2.0
                        else:
                            self.state.device_status[device_type] = True
                            self.add_log(f"{device_type.value} device repaired")
                            self.state.flash_states['devices'] = True
                            self.state.flash_timers['devices'] = 2.0
                
                # 更新闪烁状态
                for key in self.state.flash_timers:
                    if self.state.flash_timers[key] > 0:
                        self.state.flash_timers[key] -= 0.1
                        if self.state.flash_timers[key] <= 0:
                            self.state.flash_states[key] = False
                
                # 更新团队位置
                for team_id, team_data in self.state.teams.items():
                    if team_data['active'] and team_data['target']:
                        target_x, target_y = team_data['target'].location
                        current_x, current_y = team_data['position']
                        
                        # 移动到目标位置
                        dx = target_x - current_x
                        dy = target_y - current_y
                        distance = math.sqrt(dx*dx + dy*dy)
                        
                        if distance > 5:
                            speed = 100  # 像素/秒
                            move_x = (dx / distance) * speed * 0.1
                            move_y = (dy / distance) * speed * 0.1
                            team_data['position'] = (current_x + move_x, current_y + move_y)
                        else:
                            # 到达目标，完成工单
                            team_data['active'] = False
                            team_data['target'] = None
                            # 回到初始位置
                            base_x = 500 + int(team_id.split('_')[1]) * 100
                            team_data['position'] = (base_x, 450)
                            
                            # 完成工单
                            for wo in self.state.work_orders:
                                if wo.assigned_team == team_id and wo.status == MaintenanceStatus.WORK_ORDER_PROCESSING:
                                    wo.status = MaintenanceStatus.WORK_ORDER_COMPLETION
                                    wo.end_time = self.state.time
                                    self.state.completed_orders.append(wo)
                                    self.add_log(f"{team_id} completed: {wo.order_id}")
                                    break
                
                self.state.time += 0.1
                time.sleep(0.1)
                
            except Exception as e:
                print(f"Simulation error: {e}")
                break
    
    def generate_task(self):
        """生成检修任务"""
        task_types = list(TaskType)
        task_type = random.choice(task_types)
        target_equipment = random.choice(self.state.equipment_list)
        
        if task_type == TaskType.CONSTRUCTION:
            devices = [SmartDevice.ROBOT, SmartDevice.MOBILE_TERMINAL]
        elif task_type == TaskType.STATUS_MAINTENANCE:
            devices = [SmartDevice.DRONE, SmartDevice.SENSOR, SmartDevice.MOBILE_TERMINAL]
        else:
            devices = [SmartDevice.ROBOT, SmartDevice.DRONE, SmartDevice.MOBILE_TERMINAL]
        
        return MaintenanceTask(
            task_id=f"TASK_{len(self.state.task_pool) + 1}",
            task_type=task_type,
            priority=random.randint(1, 5),
            estimated_duration=random.uniform(4, 12),
            required_devices=devices,
            required_personnel=[PersonnelRole.TEAM_LEADER],
            target_equipment=target_equipment
        )
    
    def draw(self):
        """绘制界面"""
        self.screen.fill(LIGHT_GRAY)
        
        # 绘制标题
        title_text = self.font.render("Power Distribution Maintenance Simulation", True, BLACK)
        self.screen.blit(title_text, (50, 20))
        
        # 绘制时间
        time_text = self.small_font.render(f"Time: {self.state.time:.2f}", True, BLACK)
        self.screen.blit(time_text, (50, 50))
        
        # 绘制配电设备
        for equipment in self.state.equipment_list:
            x, y = equipment.location
            pygame.draw.circle(self.screen, BLUE, (int(x), int(y)), 15)
            text = self.small_font.render(f"T{equipment.equipment_id.split('_')[1]}", True, WHITE)
            self.screen.blit(text, (int(x)-8, int(y)-6))
        
        # 绘制管理组件
        self.draw_management_components()
        
        # 绘制团队
        self.draw_teams()
        
        # 绘制控制台
        self.draw_console()
        
        # 绘制智能设备
        self.draw_smart_devices()
        
        pygame.display.flip()
    
    def draw_management_components(self):
        """绘制管理组件"""
        # 策略管理
        strategy_color = YELLOW if self.state.flash_states['strategy'] else BLUE
        pygame.draw.rect(self.screen, strategy_color, (50, 500, 80, 60))
        text = self.small_font.render("Strategy", True, WHITE)
        self.screen.blit(text, (60, 520))
        
        # 计划审核
        auditor_color = YELLOW if self.state.flash_states['auditor'] else GREEN
        pygame.draw.rect(self.screen, auditor_color, (150, 500, 80, 60))
        text = self.small_font.render("Auditor", True, WHITE)
        self.screen.blit(text, (160, 520))
        
        # 智能设备
        devices_color = YELLOW if self.state.flash_states['devices'] else GRAY
        pygame.draw.rect(self.screen, devices_color, (50, 400, 80, 60))
        text = self.small_font.render("Devices", True, WHITE)
        self.screen.blit(text, (60, 420))
        
        # 两票管理
        tickets_color = YELLOW if self.state.flash_states['tickets'] else BROWN
        pygame.draw.rect(self.screen, tickets_color, (150, 400, 80, 60))
        text = self.small_font.render("Tickets", True, WHITE)
        self.screen.blit(text, (160, 420))
    
    def draw_teams(self):
        """绘制团队"""
        for team_id, team_data in self.state.teams.items():
            x, y = team_data['position']
            color = RED
            if team_data['active']:
                color = ORANGE
            
            pygame.draw.rect(self.screen, color, (int(x), int(y), 60, 40))
            text = self.small_font.render(team_id.split('_')[1], True, WHITE)
            self.screen.blit(text, (int(x)+20, int(y)+10))
    
    def draw_console(self):
        """绘制控制台"""
        console_x, console_y = 700, 100
        console_width, console_height = 280, 300
        
        # 控制台背景
        pygame.draw.rect(self.screen, GRAY, (console_x, console_y, console_width, console_height))
        pygame.draw.rect(self.screen, BLACK, (console_x, console_y, console_width, console_height), 2)
        
        # 控制台标题
        title_text = self.small_font.render("Event Console", True, WHITE)
        self.screen.blit(title_text, (console_x + 10, console_y + console_height - 20))
        
        # 绘制日志
        for i, log_entry in enumerate(self.state.event_log[-10:]):
            y_pos = console_y + console_height - 40 - (i * 25)
            if y_pos > console_y + 20:
                text = self.small_font.render(log_entry, True, GREEN)
                self.screen.blit(text, (console_x + 10, y_pos))
    
    def draw_smart_devices(self):
        """绘制智能设备"""
        for team_id, team_data in self.state.teams.items():
            if team_data['active'] and team_data['target']:
                target_x, target_y = team_data['target'].location
                
                # 绘制机器人
                if SmartDevice.ROBOT in [SmartDevice.ROBOT] and self.state.device_status[SmartDevice.ROBOT]:
                    pygame.draw.circle(self.screen, ORANGE, (int(target_x+20), int(target_y+20)), 8)
                    text = self.small_font.render("RO", True, WHITE)
                    self.screen.blit(text, (int(target_x+15), int(target_y+15)))
                
                # 绘制无人机
                if SmartDevice.DRONE in [SmartDevice.DRONE] and self.state.device_status[SmartDevice.DRONE]:
                    pygame.draw.circle(self.screen, GREEN, (int(target_x-20), int(target_y+20)), 8)
                    text = self.small_font.render("DR", True, WHITE)
                    self.screen.blit(text, (int(target_x-25), int(target_y+15)))
    
    def run(self):
        """运行仿真"""
        while self.running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        self.running = False
            
            self.draw()
            self.clock.tick(FPS)
        
        pygame.quit()

def main():
    """主函数"""
    print("开始配电检修协同过程仿真 (Pygame版本)...")
    simulation = PowerDistributionSimulation()
    simulation.run()

if __name__ == "__main__":
    main()
