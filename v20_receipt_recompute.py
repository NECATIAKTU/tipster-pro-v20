"""Independent recomputation gate; evidence only, never live authorization."""
from v20_current_execution import validate_receipt
from v20_snapshot_execution import calculate_data
from v20_ingest_commit import payload_hash


def verify_calculation(receipt):
    validate_receipt(receipt)
    output = receipt['output']
    expected = calculate_data({'run_id': output['run_id']}, receipt['inputs'], output['window'])
    recorded = {k: v for k, v in output.items() if k != 'current_input'}
    if payload_hash(expected) != payload_hash(recorded):
        raise ValueError('Independent motor recomputation mismatch')
    return {'receipt_sha256': receipt['sha256'], 'calculation_sha256': payload_hash(expected),
            'production': False, 'publication_blocked': True}
