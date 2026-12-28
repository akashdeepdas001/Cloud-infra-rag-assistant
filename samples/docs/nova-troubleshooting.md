# Nova troubleshooting (sample)

## Compute service shows down
Run `openstack compute service list`. If nova-compute is down, check `systemctl status nova-compute`
and `/var/log/nova/nova-compute.log`. Common causes are RabbitMQ connectivity and time drift.

## No valid host was found
The scheduler could not place the instance. Check free vCPU, RAM and disk in Placement,
flavor extra specs and availability zones. See `/var/log/nova/nova-scheduler.log`.
