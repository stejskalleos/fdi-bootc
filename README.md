# Foreman Discovery Image - Bootc edition

**TODO**

- Anaconda installer is not "complete"

**Links**

- [Fedora bootc](https://docs.fedoraproject.org/en-US/bootc/community/)
- [RHEL 10 bootc](https://docs.redhat.com/en/documentation/red_hat_enterprise_linux/10/html/using_image_mode_for_rhel_to_build_deploy_and_manage_operating_systems/creating-bootc-compatible-base-disk-images-by-using-bootc-image-builder)

## Container & image

```shell
podman build --security-opt label=disable -t localhost/fdi-bootc:latest .
```

```shell
podman run -it --rm \
  --security-opt label=disable localhost/fdi-bootc:latest /usr/local/bin/foreman-discovery
```

## Converting to image

### QCOW2

```shell
# As a root
mkdir -p /var/lib/containers/storage

podman run \
    --rm \
    -it \
    --privileged \
    --pull=newer \
    --security-opt label=type:unconfined_t \
    -v $(pwd)/output:/output \
    -v /var/lib/containers/storage:/var/lib/containers/storage \
    quay.io/centos-bootc/bootc-image-builder:latest \
    --type qcow2 \
    localhost/fdi-bootc:latest

# => ./output/qcow2/disk.qcow2
```

Run the vm

```shell
virt-install \
    --name fdi-bootc \
    --cpu host \
    --vcpus 4 \
    --memory 4096 \
    --import --disk ./output/qcow2/disk.qcow2,format=qcow2 \
    --os-variant fedora-eln
```

## Development

```shell
source venv/bin/activate
pip install -r requirements.txt
```
