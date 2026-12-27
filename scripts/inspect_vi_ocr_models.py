"""Static Q-030 inspection with the already approved protobuf runtime.

Selective descriptors use field numbers from ONNX v1.20.1 onnx.proto. This is
not an ONNX checker or a security clearance. Unknown fields stay opaque; local
functions/training and any external tensor data are rejected before ORT loads.
"""

import json
from collections import Counter
from pathlib import Path

from scripts.install_vi_ocr_models import APPROVED, verified


def model_type():
    from google.protobuf import descriptor_pb2, descriptor_pool, message_factory

    spec = {
        "Pair": [("key", 1, "string"), ("value", 2, "string")],
        "Tensor": [("external_data", 13, "Pair", True), ("data_location", 14, "int64")],
        "Sparse": [("values", 1, "Tensor"), ("indices", 2, "Tensor")],
        "Attr": [
            ("t", 5, "Tensor"),
            ("g", 6, "Graph"),
            ("tensors", 10, "Tensor", True),
            ("graphs", 11, "Graph", True),
            ("sparse_tensor", 22, "Sparse"),
            ("sparse_tensors", 23, "Sparse", True),
        ],
        "Node": [
            ("op_type", 4, "string"),
            ("attribute", 5, "Attr", True),
            ("domain", 7, "string"),
        ],
        "Dim": [("dim_value", 1, "int64"), ("dim_param", 2, "string")],
        "Shape": [("dim", 1, "Dim", True)],
        "TensorType": [("elem_type", 1, "int64"), ("shape", 2, "Shape")],
        "Type": [("tensor_type", 1, "TensorType")],
        "Value": [("name", 1, "string"), ("type", 2, "Type")],
        "Graph": [
            ("node", 1, "Node", True),
            ("initializer", 5, "Tensor", True),
            ("input", 11, "Value", True),
            ("output", 12, "Value", True),
            ("sparse_initializer", 15, "Sparse", True),
        ],
        "Model": [
            ("ir_version", 1, "int64"),
            ("graph", 7, "Graph"),
            ("metadata_props", 14, "Pair", True),
            ("training_info", 20, "bytes", True),
            ("functions", 25, "bytes", True),
        ],
    }
    file = descriptor_pb2.FileDescriptorProto(
        name="vibe_q030_inspection.proto", package="vibe_q030", syntax="proto2"
    )
    scalar = {"string": 9, "int64": 3, "bytes": 12}
    for name, fields in spec.items():
        message = file.message_type.add(name=name)
        for field in fields:
            key, number, kind, *repeated = field
            item = message.field.add(
                name=key,
                number=number,
                label=3 if repeated else 1,
                type=scalar.get(kind, 11),
            )
            if kind not in scalar:
                item.type_name = ".vibe_q030." + kind
    pool = descriptor_pool.DescriptorPool()
    pool.Add(file)
    return message_factory.GetMessageClass(
        pool.FindMessageTypeByName("vibe_q030.Model")
    )


def inspect(raw):
    if not 0 < len(raw) <= 16 * 1024**2:
        raise ValueError("model_inspection_byte_limit")
    model = model_type()()
    model.ParseFromString(raw)
    if not model.HasField("graph") or not 1 <= model.ir_version <= 13:
        raise ValueError("unsupported_model_graph")
    if model.training_info or model.functions:
        raise ValueError("model_functions_or_training_not_allowed")
    budget = [20000]
    counts = Counter()

    def tensor(value):
        if value.external_data or value.data_location != 0:
            raise ValueError("external_tensor_data_not_allowed")
        counts["tensors"] += 1

    def sparse(value):
        tensor(value.values)
        tensor(value.indices)

    def graph(value, depth=0):
        if depth > 16:
            raise ValueError("model_graph_depth_limit")
        counts["graphs"] += 1
        for item in value.initializer:
            tensor(item)
        for item in value.sparse_initializer:
            sparse(item)
        for node in value.node:
            budget[0] -= 1
            if budget[0] < 0 or node.domain not in ("", "ai.onnx"):
                raise ValueError("unsupported_model_operator_domain_or_budget")
            counts["op:" + node.op_type] += 1
            for attr in node.attribute:
                if attr.HasField("t"):
                    tensor(attr.t)
                if attr.HasField("sparse_tensor"):
                    sparse(attr.sparse_tensor)
                for item in attr.tensors:
                    tensor(item)
                for item in attr.sparse_tensors:
                    sparse(item)
                if attr.HasField("g"):
                    graph(attr.g, depth + 1)
                for item in attr.graphs:
                    graph(item, depth + 1)

    graph(model.graph)
    metadata = {}
    for item in model.metadata_props:
        if (
            item.key in metadata
            or len(item.key) > 256
            or len(item.value) > 65536
            or len(metadata) >= 64
        ):
            raise ValueError("invalid_model_metadata")
        metadata[item.key] = item.value

    def shape(value):
        tensor_type = value.type.tensor_type
        return {
            "name": value.name,
            "elem_type": tensor_type.elem_type,
            "shape": [
                d.dim_value if d.HasField("dim_value") else d.dim_param
                for d in tensor_type.shape.dim
            ],
        }

    return {
        "ir_version": model.ir_version,
        "metadata": metadata,
        "inputs": [shape(v) for v in model.graph.input],
        "outputs": [shape(v) for v in model.graph.output],
        "counts": dict(counts),
        "external_tensor_data": False,
        "local_functions_or_training": False,
        "standard_operator_domains_only": True,
    }


def main():
    root = Path("models/ocr-vi")
    for name, (size, checksum) in APPROVED.items():
        verified(root / name, size, checksum)
    report = inspect((root / "ppocrv5_vi_rec.onnx").read_bytes())
    dictionary = (root / "vi_dict.txt").read_text(encoding="utf-8").splitlines()
    report["dictionary"] = {
        "lines": len(dictionary),
        "duplicates": len(dictionary) - len(set(dictionary)),
        "empty_lines": dictionary.count(""),
        "space_lines": dictionary.count(" "),
        "required_present": {c: c in dictionary for c in "ệồềếọđăâêôơưĐĂÂÊÔƠƯ"},
    }
    report["inference_run"] = False
    output = Path("artifacts/T-013/vietnamese-runtime/static-inspection.json")
    output.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(
        json.dumps(
            {k: v for k, v in report.items() if k != "counts"}, ensure_ascii=True
        ),
        flush=True,
    )


if __name__ == "__main__":
    main()
