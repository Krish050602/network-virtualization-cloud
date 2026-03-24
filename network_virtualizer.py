"""
Network Virtualization Simulator for Cloud Computing
Demonstrates Virtual Private Clouds, Subnets, and Network Isolation
Author: Cloud Computing Project
Date: 2024
"""

import uuid
import ipaddress
from typing import Dict, List, Optional
from dataclasses import dataclass, field
from enum import Enum

class VMState(Enum):
    """Virtual Machine States"""
    RUNNING = "running"
    STOPPED = "stopped"

@dataclass
class VM:
    """Virtual Machine Model"""
    vm_id: str
    name: str
    private_ip: str
    state: VMState = VMState.STOPPED
    
    def start(self):
        """Start the virtual machine"""
        self.state = VMState.RUNNING
    
    def stop(self):
        """Stop the virtual machine"""
        self.state = VMState.STOPPED

@dataclass
class Subnet:
    """Virtual Subnet Model"""
    subnet_id: str
    name: str
    cidr: str
    gateway: str
    vms: Dict[str, VM] = field(default_factory=dict)
    
    def allocate_ip(self) -> Optional[str]:
        """Allocate an IP address from subnet range"""
        used_ips = [vm.private_ip for vm in self.vms.values()]
        network = ipaddress.ip_network(self.cidr)
        
        for ip in network.hosts():
            ip_str = str(ip)
            if ip_str != self.gateway and ip_str not in used_ips:
                return ip_str
        return None
    
    def create_vm(self, name: str) -> Optional[VM]:
        """Create a virtual machine in this subnet"""
        ip = self.allocate_ip()
        if not ip:
            return None
        
        vm = VM(
            vm_id=f"vm-{uuid.uuid4().hex[:6]}",
            name=name,
            private_ip=ip
        )
        self.vms[vm.vm_id] = vm
        return vm
    
    def get_vm_count(self) -> int:
        """Get total number of VMs in subnet"""
        return len(self.vms)
    
    def list_vms(self) -> List[str]:
        """List all VM names in subnet"""
        return [vm.name for vm in self.vms.values()]

@dataclass
class VPC:
    """Virtual Private Cloud Model"""
    vpc_id: str
    name: str
    cidr: str
    subnets: Dict[str, Subnet] = field(default_factory=dict)
    
    def add_subnet(self, name: str, cidr: str) -> Optional[Subnet]:
        """Create a subnet within the VPC"""
        try:
            subnet_network = ipaddress.ip_network(cidr)
            vpc_network = ipaddress.ip_network(self.cidr)
            
            # Check if subnet is within VPC CIDR
            if not subnet_network.subnet_of(vpc_network):
                print(f"❌ Error: {cidr} is not within VPC {self.cidr}")
                return None
            
            # Check for CIDR overlap with existing subnets
            for existing in self.subnets.values():
                if ipaddress.ip_network(existing.cidr).overlaps(subnet_network):
                    print(f"❌ Error: CIDR {cidr} overlaps with existing subnet {existing.name}")
                    return None
            
            # First usable IP as gateway
            gateway = str(list(subnet_network.hosts())[0])
            
            subnet = Subnet(
                subnet_id=f"subnet-{uuid.uuid4().hex[:6]}",
                name=name,
                cidr=cidr,
                gateway=gateway
            )
            
            self.subnets[subnet.subnet_id] = subnet
            print(f"✓ Subnet '{name}' created with CIDR {cidr}")
            return subnet
            
        except ValueError as e:
            print(f"❌ Invalid CIDR format: {e}")
            return None
        except Exception as e:
            print(f"❌ Error creating subnet: {e}")
            return None
    
    def create_vm(self, subnet_id: str, vm_name: str) -> Optional[VM]:
        """Create a virtual machine in specified subnet"""
        if subnet_id not in self.subnets:
            print(f"❌ Subnet {subnet_id} not found")
            return None
        
        subnet = self.subnets[subnet_id]
        vm = subnet.create_vm(vm_name)
        
        if vm:
            print(f"✓ VM '{vm_name}' created with IP {vm.private_ip}")
        else:
            print(f"❌ Failed to create VM - no available IP addresses")
        
        return vm
    
    def show_topology(self):
        """Display complete network topology"""
        print(f"\n{'='*60}")
        print(f"🌐 VPC: {self.name} ({self.vpc_id})")
        print(f"📡 CIDR Block: {self.cidr}")
        print(f"{'='*60}")
        
        if not self.subnets:
            print("   No subnets configured")
            return
        
        total_vms = 0
        for idx, subnet in enumerate(self.subnets.values()):
            total_vms += len(subnet.vms)
            print(f"\n├── 📁 Subnet {idx+1}: {subnet.name}")
            print(f"│   ├── ID: {subnet.subnet_id}")
            print(f"│   ├── CIDR: {subnet.cidr}")
            print(f"│   ├── Gateway: {subnet.gateway}")
            print(f"│   └── Virtual Machines: {len(subnet.vms)}")
            
            if subnet.vms:
                for vm in subnet.vms.values():
                    status = "🟢" if vm.state == VMState.RUNNING else "🔴"
                    print(f"│       ├── {status} {vm.name}")
                    print(f"│       │   ├── ID: {vm.vm_id}")
                    print(f"│       │   └── IP: {vm.private_ip}")
        
        print(f"\n📊 Summary: {len(self.subnets)} subnets, {total_vms} virtual machines")

class NetworkVirtualizationManager:
    """Main manager for multi-tenant network virtualization"""
    
    def __init__(self):
        self.vpcs: Dict[str, VPC] = {}
        self.tenants: Dict[str, List[str]] = {}  # tenant_id -> list of vpc_ids
    
    def create_vpc(self, tenant_id: str, name: str, cidr: str) -> Optional[VPC]:
        """Create a new Virtual Private Cloud for a tenant"""
        # Validate CIDR format
        try:
            ipaddress.ip_network(cidr)
        except ValueError:
            print(f"❌ Invalid CIDR format: {cidr}")
            return None
        
        # Check for duplicate VPC names for same tenant
        if tenant_id in self.tenants:
            for vpc_id in self.tenants[tenant_id]:
                if self.vpcs[vpc_id].name == name:
                    print(f"❌ VPC '{name}' already exists for tenant {tenant_id}")
                    return None
        
        vpc = VPC(
            vpc_id=f"vpc-{uuid.uuid4().hex[:6]}",
            name=name,
            cidr=cidr
        )
        
        self.vpcs[vpc.vpc_id] = vpc
        
        if tenant_id not in self.tenants:
            self.tenants[tenant_id] = []
        self.tenants[tenant_id].append(vpc.vpc_id)
        
        print(f"✓ VPC '{name}' created for tenant '{tenant_id}' with CIDR {cidr}")
        return vpc
    
    def get_vpc(self, vpc_id: str) -> Optional[VPC]:
        """Retrieve a VPC by ID"""
        return self.vpcs.get(vpc_id)
    
    def get_tenant_vpcs(self, tenant_id: str) -> List[VPC]:
        """Get all VPCs belonging to a tenant"""
        vpc_list = []
        if tenant_id in self.tenants:
            for vpc_id in self.tenants[tenant_id]:
                vpc_list.append(self.vpcs[vpc_id])
        return vpc_list
    
    def delete_vpc(self, vpc_id: str) -> bool:
        """Delete a VPC and all its resources"""
        if vpc_id not in self.vpcs:
            return False
        
        # Remove from tenant mapping
        for tenant_id, vpc_ids in self.tenants.items():
            if vpc_id in vpc_ids:
                vpc_ids.remove(vpc_id)
                break
        
        # Delete VPC
        del self.vpcs[vpc_id]
        return True
    
    def list_all_tenants(self):
        """Display all tenants and their network resources"""
        print("\n" + "="*70)
        print("🏢 MULTI-TENANT NETWORK OVERVIEW")
        print("="*70)
        
        if not self.tenants:
            print("   No tenants configured")
            return
        
        total_vpcs = 0
        total_subnets = 0
        total_vms = 0
        
        for tenant_id, vpc_ids in self.tenants.items():
            print(f"\n📦 Tenant: {tenant_id}")
            print(f"   └── VPCs: {len(vpc_ids)}")
            
            for vpc_id in vpc_ids:
                vpc = self.vpcs[vpc_id]
                total_vpcs += 1
                subnet_count = len(vpc.subnets)
                vm_count = sum(len(subnet.vms) for subnet in vpc.subnets.values())
                total_subnets += subnet_count
                total_vms += vm_count
                
                print(f"       ├── 🌐 {vpc.name} ({vpc.vpc_id})")
                print(f"       │   ├── CIDR: {vpc.cidr}")
                print(f"       │   ├── Subnets: {subnet_count}")
                print(f"       │   └── VMs: {vm_count}")
        
        print(f"\n{'='*70}")
        print(f"📈 TOTAL RESOURCES:")
        print(f"   • Tenants: {len(self.tenants)}")
        print(f"   • VPCs: {total_vpcs}")
        print(f"   • Subnets: {total_subnets}")
        print(f"   • Virtual Machines: {total_vms}")
        print("="*70)
    
    def network_isolation_report(self):
        """Generate report showing network isolation between tenants"""
        print("\n" + "="*70)
        print("🔒 NETWORK ISOLATION REPORT")
        print("="*70)
        print("\nEach tenant has completely isolated network space:")
        print("-"*70)
        
        for tenant_id, vpc_ids in self.tenants.items():
            print(f"\n🏢 {tenant_id}:")
            for vpc_id in vpc_ids:
                vpc = self.vpcs[vpc_id]
                print(f"   └── VPC: {vpc.name}")
                print(f"       └── Private IP Range: {vpc.cidr}")
                print(f"           (Isolated from other tenants)")

def run_demo():
    """Run demonstration of network virtualization"""
    
    print("="*70)
    print("🚀 NETWORK VIRTUALIZATION SIMULATOR")
    print("Cloud Computing - Multi-Tenant Network Isolation")
    print("="*70)
    
    # Initialize manager
    manager = NetworkVirtualizationManager()
    
    # ========== TENANT 1: TechCorp (E-commerce Platform) ==========
    print("\n" + "🎯"*35)
    print("Setting up TechCorp - E-commerce Platform")
    print("🎯"*35)
    
    techcorp_vpc = manager.create_vpc("TechCorp", "Production-VPC", "10.0.0.0/16")
    
    if techcorp_vpc:
        # Create subnets for different tiers
        web_subnet = techcorp_vpc.add_subnet("Web-Tier", "10.0.1.0/24")
        app_subnet = techcorp_vpc.add_subnet("App-Tier", "10.0.2.0/24")
        db_subnet = techcorp_vpc.add_subnet("Database-Tier", "10.0.3.0/24")
        
        # Deploy virtual machines
        if web_subnet:
            web_subnet.create_vm("web-server-1")
            web_subnet.create_vm("web-server-2")
            web_vm3 = web_subnet.create_vm("web-server-3")
            if web_vm3:
                web_vm3.start()
        
        if app_subnet:
            app_subnet.create_vm("app-server-1")
            app_subnet.create_vm("app-server-2")
        
        if db_subnet:
            db_vm = db_subnet.create_vm("database-master")
            if db_vm:
                db_vm.start()
            db_subnet.create_vm("database-slave")
    
    # ========== TENANT 2: StartupInc (SaaS Startup) ==========
    print("\n" + "🚀"*35)
    print("Setting up StartupInc - SaaS Platform")
    print("🚀"*35)
    
    startup_vpc = manager.create_vpc("StartupInc", "Dev-Prod-VPC", "172.16.0.0/12")
    
    if startup_vpc:
        frontend_subnet = startup_vpc.add_subnet("Frontend", "172.16.1.0/24")
        backend_subnet = startup_vpc.add_subnet("Backend", "172.16.2.0/24")
        
        if frontend_subnet:
            frontend_subnet.create_vm("frontend-1")
            frontend_subnet.create_vm("frontend-2")
        
        if backend_subnet:
            backend_subnet.create_vm("api-server-1")
            backend_vm = backend_subnet.create_vm("api-server-2")
            if backend_vm:
                backend_vm.start()
    
    # ========== TENANT 3: EnterpriseCo (Large Corporation) ==========
    print("\n" + "🏢"*35)
    print("Setting up EnterpriseCo - Corporate Infrastructure")
    print("🏢"*35)
    
    enterprise_vpc = manager.create_vpc("EnterpriseCo", "Corporate-VPC", "192.168.0.0/16")
    
    if enterprise_vpc:
        management_subnet = enterprise_vpc.add_subnet("Management", "192.168.1.0/24")
        production_subnet = enterprise_vpc.add_subnet("Production", "192.168.2.0/24")
        development_subnet = enterprise_vpc.add_subnet("Development", "192.168.3.0/24")
        
        if management_subnet:
            management_subnet.create_vm("admin-console")
        
        if production_subnet:
            prod_vm = production_subnet.create_vm("prod-app-1")
            if prod_vm:
                prod_vm.start()
            production_subnet.create_vm("prod-app-2")
        
        if development_subnet:
            development_subnet.create_vm("dev-server-1")
            development_subnet.create_vm("dev-server-2")
    
    # ========== DISPLAY REPORTS ==========
    
    # List all tenants and resources
    manager.list_all_tenants()
    
    # Show network isolation
    manager.network_isolation_report()
    
    # Show detailed topology for TechCorp
    techcorp_vpc = manager.get_vpc(manager.tenants["TechCorp"][0]) if "TechCorp" in manager.tenants else None
    if techcorp_vpc:
        techcorp_vpc.show_topology()
    
    # ========== DEMONSTRATE NETWORK MANAGEMENT ==========
    print("\n" + "⚙️"*35)
    print("Network Management Operations Demo")
    print("⚙️"*35)
    
    # Start/Stop VM demonstration
    if techcorp_vpc and techcorp_vpc.subnets:
        first_subnet = list(techcorp_vpc.subnets.values())[0]
        if first_subnet.vms:
            first_vm = list(first_subnet.vms.values())[0]
            print(f"\n📌 Managing VM: {first_vm.name}")
            print(f"   Current State: {first_vm.state.value}")
            
            first_vm.start()
            print(f"   ✓ Started VM: {first_vm.name} (State: {first_vm.state.value})")
            
            first_vm.stop()
            print(f"   ✓ Stopped VM: {first_vm.name} (State: {first_vm.state.value})")
    
    print("\n" + "="*70)
    print("✅ Network Virtualization Demo Completed Successfully!")
    print("="*70)
    print("\n📚 Key Concepts Demonstrated:")
    print("   ✓ Virtual Private Clouds (VPCs) with CIDR blocks")
    print("   ✓ Network segmentation using subnets")
    print("   ✓ Multi-tenancy with complete network isolation")
    print("   ✓ IP address allocation and management")
    print("   ✓ Virtual machine deployment and lifecycle management")
    print("   ✓ Network topology visualization")
    print("="*70)

if __name__ == "__main__":
    run_demo()
