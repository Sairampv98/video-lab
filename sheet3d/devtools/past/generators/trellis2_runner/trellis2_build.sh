cd /content/g
export CUDA_HOME=/usr/local/cuda TORCH_CUDA_ARCH_LIST=7.5
git clone -q --depth 1 --recurse-submodules --shallow-submodules https://github.com/microsoft/TRELLIS.2.git t2
git clone -q --depth 1 --recursive https://github.com/JeffreyXiang/FlexGEMM.git fg
git clone -q --depth 1 --recursive https://github.com/JeffreyXiang/CuMesh.git cm
apt-get install -y -qq libeigen3-dev libjpeg-dev >/dev/null 2>&1
pip install -q easydict trimesh plyfile zstandard ninja onnx onnxruntime 2>&1 | tail -2
pip install -q --no-deps git+https://github.com/EasternJournalist/utils3d.git@9a4eb15e4021b67b12c460c7057d642626897ec8 2>&1 | tail -1
sed -i 's/c++17/c++20/g' fg/setup.py cm/setup.py t2/o-voxel/setup.py
echo CLONED
pip install ./t2/o-voxel --no-build-isolation --no-deps > ov.log 2>&1; echo ovoxel $?
pip install ./fg --no-build-isolation --no-deps > fg.log 2>&1; echo flexgemm $?
pip install ./cm --no-build-isolation --no-deps > cm.log 2>&1; echo cumesh $?
echo BDONE
