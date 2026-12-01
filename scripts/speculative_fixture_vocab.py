"""Copy the exact validated Qwen3 target vocabulary into validation sidecars."""

import hashlib
import json
from verification_workspace import destination, write_report


def install_target_vocab_bridge(converter_class, label):
    import gguf

    target = destination('native-capabilities/models/dflash/Qwen3-4B-Q4_K_M.gguf')
    with target.open('rb') as stream:
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    assert digest == '7485fe6f11af29433bc51cab58009521f205840f5b4ae3a32fa7f92e8534fdf5'
    reader = gguf.GGUFReader(target, 'r')

    def set_vocab(self):
        tokens = reader.get_field(gguf.Keys.Tokenizer.LIST).contents()
        assert len(tokens) == self.hparams['vocab_size']
        copied = []
        for field in reader.fields.values():
            if not field.name.startswith('tokenizer.') or field.name == 'tokenizer.ggml.mask_token_id':
                continue
            subtype = field.types[-1] if field.types[0] == gguf.GGUFValueType.ARRAY else None
            self.gguf_writer.add_key_value(field.name, field.contents(), field.types[0], sub_type=subtype)
            copied.append(field.name)
        self.gguf_writer.add_mask_token_id(self.hparams['dflash_config']['mask_token_id'])
        write_report(label + '-target-vocab-20261201.json', {
            'target': str(target), 'targetSha256': digest, 'vocabSize': len(tokens),
            'copiedFields': copied, 'maskTokenId': self.hparams['dflash_config']['mask_token_id'],
            'scope': 'Exact pinned target tokenizer metadata copied to the draft; no unknown-tokenizer fallback and no execution of checkpoint-supplied Python code.',
        })

    converter_class.set_vocab = set_vocab
