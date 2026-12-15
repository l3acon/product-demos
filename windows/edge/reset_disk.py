"""Restore only the configured disposable demo host. Run in the AWS-equipped EE."""

import sys
import time

import boto3


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def main(region, instance_id, hostname, snapshot_id, original_volume, address):
    ec2 = boto3.client("ec2", region_name=region)

    def instance():
        result = ec2.describe_instances(InstanceIds=[instance_id])
        return result["Reservations"][0]["Instances"][0]

    vm = instance()
    tags = {tag["Key"]: tag["Value"] for tag in vm["Tags"]}
    require(
        tags.get("Name") == hostname
        and tags.get("deployment") == "edge_demo"
        and tags.get("blueprint") == "windows_full"
        and vm["State"]["Name"] == "running"
        and address in (vm.get("PublicIpAddress"), vm.get("PrivateIpAddress")),
        "The live instance must match the dedicated Windows demo inventory.",
    )
    root = vm["RootDeviceName"]
    disks = vm["BlockDeviceMappings"]
    require(
        len(disks) == 1
        and disks[0]["DeviceName"] == root
        and disks[0]["Ebs"]["DeleteOnTermination"],
        "Expected one disposable root disk.",
    )
    old = disks[0]["Ebs"]["VolumeId"]
    snapshot = ec2.describe_snapshots(OwnerIds=["self"], SnapshotIds=[snapshot_id])[
        "Snapshots"
    ][0]
    require(
        snapshot["VolumeId"] == original_volume and snapshot["State"] == "completed",
        "Expected a completed baseline snapshot of the configured original disk.",
    )
    if old != original_volume:
        volume = ec2.describe_volumes(VolumeIds=[old])["Volumes"][0]
        require(
            volume.get("SnapshotId") == snapshot_id, "Unexpected root volume lineage."
        )
    task = ec2.create_replace_root_volume_task(
        InstanceId=instance_id, SnapshotId=snapshot_id, DeleteReplacedRootVolume=True
    )["ReplaceRootVolumeTask"]["ReplaceRootVolumeTaskId"]
    print("EC2 root replacement", task, flush=True)
    for _ in range(90):
        time.sleep(10)
        result = ec2.describe_replace_root_volume_tasks(ReplaceRootVolumeTaskIds=[task])
        state = result["ReplaceRootVolumeTasks"][0]["TaskState"]
        if state == "succeeded":
            new = instance()["BlockDeviceMappings"][0]["Ebs"]["VolumeId"]
            require(new != old, "Replacement disk not visible yet.")
            print("Restored root volume", new)
            return
        require(
            state in ("pending", "in-progress"), f"Replacement {task} entered {state}"
        )
    raise TimeoutError(f"Check replacement {task} before retrying.")


if __name__ == "__main__":
    main(*sys.argv[1:])
