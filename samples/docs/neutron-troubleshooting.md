# Neutron troubleshooting (sample)

## Instance gets no IP address
Check `openstack network agent list`. The DHCP agent must be alive. Inspect the
namespace with `ip netns list` and confirm security groups allow DHCP traffic.

## Floating IP unreachable
Confirm the router has an external gateway and the security group allows ICMP and SSH.
