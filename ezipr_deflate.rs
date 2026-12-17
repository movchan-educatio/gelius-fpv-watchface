//! EZIP's hardware subset of DEFLATE. SF32LB52 rejects stored and fixed
//! blocks (BTYPE=0/1), including a tail after otherwise valid dynamic blocks.
//! Preserve the compressor's LZ matches and existing dynamic blocks, emitting
//! explicit dynamic tables for other blocks instead of retrying compression.
use crate::stream::{
    BitReader, CODE_LENGTH_ORDER, DISTANCE_EXTRA, HuffmanTree, LENGTH_EXTRA, read_dynamic_trees,
};
use crate::{Error, ErrorKind, Result};

#[derive(Default)]
struct BitWriter {
    bytes: Vec<u8>,
    position: usize,
}
impl BitWriter {
    fn write(&mut self, mut value: usize, mut count: u8) {
        while count != 0 {
            let shift = self.position % 8;
            if shift == 0 {
                self.bytes.push(0);
            }
            let take = usize::from(count).min(8 - shift);
            self.bytes[self.position / 8] |= ((value & ((1 << take) - 1)) as u8) << shift;
            self.position += take;
            value >>= take;
            count -= take as u8;
        }
    }
    #[cfg(test)]
    fn align(&mut self) {
        while !self.position.is_multiple_of(8) {
            self.write(0, 1);
        }
    }
    fn copy(&mut self, input: &[u8], mut start: usize, end: usize) {
        while start < end {
            if start.is_multiple_of(8) && self.position.is_multiple_of(8) {
                let bytes = (end - start) / 8;
                self.bytes
                    .extend_from_slice(&input[start / 8..start / 8 + bytes]);
                start += bytes * 8;
                self.position += bytes * 8;
                if start == end {
                    break;
                }
            }
            let take = (end - start).min(8 - start % 8);
            self.write(usize::from(input[start / 8] >> (start % 8)), take as u8);
            start += take;
        }
    }
}

struct Codes(Vec<(usize, u8)>);
impl Codes {
    fn new(lengths: &[u8]) -> Self {
        let mut counts = [0usize; 16];
        for &length in lengths {
            if length != 0 {
                counts[length as usize] += 1;
            }
        }
        let mut next = [0; 16];
        for n in 1..16 {
            next[n] = (next[n - 1] + counts[n - 1]) << 1;
        }
        Self(
            lengths
                .iter()
                .map(|&length| {
                    let code = next[length as usize];
                    if length != 0 {
                        next[length as usize] += 1;
                    }
                    (
                        if length == 0 {
                            0
                        } else {
                            code.reverse_bits() >> (usize::BITS - u32::from(length))
                        },
                        length,
                    )
                })
                .collect(),
        )
    }
    fn write(&self, out: &mut BitWriter, symbol: usize) {
        let (code, length) = self.0[symbol];
        out.write(code, length);
    }
}

fn fixed_lengths() -> Vec<u8> {
    [vec![8; 144], vec![9; 112], vec![7; 24], vec![8; 8]].concat()
}

// Complete canonical trees close to the fixed trees, excluding the reserved
// literal/length and distance symbols that dynamic headers cannot portably use.
fn replacement_header(out: &mut BitWriter) -> (Codes, Codes) {
    let literal = [
        vec![8; 144],
        vec![9; 112],
        vec![7; 24],
        vec![8; 4],
        vec![7; 2],
    ]
    .concat();
    let distance = [vec![4; 2], vec![5; 28]].concat();
    let mut lengths = [0; 19];
    for n in [4, 5] {
        lengths[n] = 2;
    }
    for n in [7, 8, 9, 16] {
        lengths[n] = 3;
    }
    dynamic_header(out, &literal, &distance, &lengths)
}

fn stored_header(out: &mut BitWriter) -> Codes {
    // 255 eight-bit literals plus two nine-bit codes (literal 255 and EOB)
    // form a complete tree without adding 12.5% to incompressible byte data.
    let mut literal = [8; 257];
    literal[255..].fill(9);
    let mut lengths = [0; 19];
    for n in [1, 8, 9, 16] {
        lengths[n] = 2;
    }
    dynamic_header(out, &literal, &[1, 1], &lengths).0
}

fn dynamic_header(
    out: &mut BitWriter,
    literal: &[u8],
    distance: &[u8],
    lengths: &[u8; 19],
) -> (Codes, Codes) {
    let count = CODE_LENGTH_ORDER
        .iter()
        .rposition(|&n| lengths[n] != 0)
        .unwrap()
        + 1;
    out.write(literal.len() - 257, 5);
    out.write(distance.len() - 1, 5);
    out.write(count - 4, 4);
    for &n in &CODE_LENGTH_ORDER[..count] {
        out.write(lengths[n] as usize, 3);
    }
    let codes = Codes::new(lengths);
    let all = [literal, distance].concat();
    let mut at = 0;
    while at < all.len() {
        let length = all[at];
        codes.write(out, length as usize);
        at += 1;
        let mut repeated = all[at..].iter().take_while(|&&n| n == length).count();
        at += repeated;
        while repeated >= 3 {
            let count = repeated.min(6);
            codes.write(out, 16);
            out.write(count - 3, 2);
            repeated -= count;
        }
        for _ in 0..repeated {
            codes.write(out, length as usize);
        }
    }
    (Codes::new(literal), Codes::new(distance))
}

pub(crate) fn dynamic_blocks(input: &[u8]) -> Result<Vec<u8>> {
    let mut reader = BitReader::new(input);
    let mut out = BitWriter::default();
    let mut changed = false;
    loop {
        let start = reader.bit_position;
        let final_block = reader.read_bits(1)?;
        let kind = reader.read_bits(2)?;
        if kind == 0 {
            reader.align_byte();
            let lengths = reader.read_aligned_bytes(4)?;
            let count = u16::from_le_bytes([lengths[0], lengths[1]]);
            if count != !u16::from_le_bytes([lengths[2], lengths[3]]) {
                return Err(Error::new(
                    ErrorKind::InvalidCompression,
                    "invalid stored block length",
                ));
            }
            let data = reader.read_aligned_bytes(count as usize)?;
            if !changed {
                out.copy(input, 0, start);
                changed = true;
            }
            out.write(final_block, 1);
            out.write(2, 2);
            let codes = stored_header(&mut out);
            for &byte in data {
                codes.write(&mut out, byte as usize);
            }
            codes.write(&mut out, 256);
        } else {
            let (lit, dist, replacement) = match kind {
                1 => {
                    if !changed {
                        out.copy(input, 0, start);
                        changed = true;
                    }
                    out.write(final_block, 1);
                    out.write(2, 2);
                    let codes = replacement_header(&mut out);
                    (
                        HuffmanTree::from_lengths(&fixed_lengths())?,
                        HuffmanTree::from_lengths(&[5; 32])?,
                        Some(codes),
                    )
                }
                2 => {
                    let (lit, dist) = read_dynamic_trees(&mut reader)?;
                    (lit, dist, None)
                }
                _ => {
                    return Err(Error::new(
                        ErrorKind::InvalidCompression,
                        "reserved DEFLATE block type",
                    ));
                }
            };
            loop {
                let symbol = lit.decode(&mut reader)? as usize;
                if symbol > 285 {
                    return Err(Error::new(
                        ErrorKind::InvalidCompression,
                        "reserved length symbol",
                    ));
                }
                if let Some((codes, _)) = &replacement {
                    codes.write(&mut out, symbol);
                }
                if symbol == 256 {
                    break;
                }
                if symbol > 256 {
                    let extra = LENGTH_EXTRA[symbol - 257];
                    let value = reader.read_bits(extra)?;
                    if replacement.is_some() {
                        out.write(value, extra);
                    }
                    let symbol = dist.decode(&mut reader)? as usize;
                    let &extra = DISTANCE_EXTRA.get(symbol).ok_or_else(|| {
                        Error::new(ErrorKind::InvalidCompression, "reserved distance symbol")
                    })?;
                    let value = reader.read_bits(extra)?;
                    if let Some((_, codes)) = &replacement {
                        codes.write(&mut out, symbol);
                        out.write(value, extra);
                    }
                }
            }
            if replacement.is_none() && changed {
                out.copy(input, start, reader.bit_position);
            }
        }
        if final_block != 0 {
            break;
        }
    }
    Ok(if changed { out.bytes } else { input.to_vec() })
}

#[cfg(test)]
pub(crate) mod tests {
    use super::*;

    pub(crate) fn assert_dynamic_only(input: &[u8]) {
        let mut reader = BitReader::new(input);
        loop {
            let final_block = reader.read_bits(1).unwrap();
            assert_eq!(reader.read_bits(2).unwrap(), 2, "non-dynamic block");
            let (lit, dist) = read_dynamic_trees(&mut reader).unwrap();
            loop {
                let symbol = lit.decode(&mut reader).unwrap() as usize;
                match symbol {
                    0..=255 => {}
                    256 => break,
                    257..=285 => {
                        reader.read_bits(LENGTH_EXTRA[symbol - 257]).unwrap();
                        let distance = dist.decode(&mut reader).unwrap() as usize;
                        reader.read_bits(DISTANCE_EXTRA[distance]).unwrap();
                    }
                    _ => panic!("reserved length symbol"),
                }
            }
            if final_block != 0 {
                break;
            }
        }
    }

    fn inflate(bytes: &[u8]) -> Vec<u8> {
        miniz_oxide::inflate::decompress_to_vec(bytes).unwrap()
    }

    #[test]
    fn bit_copy_preserves_every_source_and_destination_alignment() {
        let input = [0x13, 0xaf, 0x58, 0xd2, 0xff, 0, 0x81];
        for prefix in 0..8 {
            for start in 0..16 {
                for end in start..=input.len() * 8 {
                    let mut out = BitWriter::default();
                    out.write(0x55, prefix);
                    out.copy(&input, start, end);
                    out.write(0x15, 5);
                    let bits: Vec<_> = (0..prefix)
                        .map(|n| (0x55 >> n) & 1)
                        .chain((start..end).map(|n| (input[n / 8] >> (n % 8)) & 1))
                        .chain((0..5).map(|n| (0x15 >> n) & 1))
                        .collect();
                    assert_eq!(out.position, bits.len());
                    for (n, bit) in bits.into_iter().enumerate() {
                        assert_eq!((out.bytes[n / 8] >> (n % 8)) & 1, bit);
                    }
                }
            }
        }
    }

    #[test]
    fn lookup_decodes_all_code_lengths_and_short_final_codes() {
        // Complete tree containing every length up to DEFLATE's limit.
        let lengths: Vec<_> = (1..=15).chain([15]).collect();
        let codes = Codes::new(&lengths);
        let tree = HuffmanTree::from_lengths(&lengths).unwrap();
        for prefix in 0..8 {
            let mut out = BitWriter::default();
            out.write(0, prefix);
            for symbol in 0..lengths.len() {
                codes.write(&mut out, symbol);
            }
            codes.write(&mut out, 0);
            let mut reader = BitReader::new(&out.bytes);
            reader.read_bits(prefix).unwrap();
            for symbol in 0..lengths.len() {
                assert_eq!(tree.decode(&mut reader).unwrap() as usize, symbol);
            }
            assert_eq!(tree.decode(&mut reader).unwrap(), 0);
            assert_eq!(reader.bit_position, out.position);
        }
        let mut empty = BitReader::new(&[]);
        assert!(tree.decode(&mut empty).is_err());
        let mut truncated = BitReader::new(&[0xff]);
        assert!(tree.decode(&mut truncated).is_err());
        let incomplete = HuffmanTree::from_lengths(&[2]).unwrap();
        assert!(
            incomplete
                .decode(&mut BitReader::new(&[0xff, 0xff]))
                .is_err()
        );
        assert!(HuffmanTree::from_lengths(&[1, 1, 1]).is_err());
    }

    fn fixed(out: &mut BitWriter, final_block: bool, data: &[u8]) {
        out.write(usize::from(final_block), 1);
        out.write(1, 2);
        let codes = Codes::new(&fixed_lengths());
        for &byte in data {
            codes.write(out, byte as usize);
        }
        codes.write(out, 256);
    }

    #[test]
    fn fixed_tail_from_the_watch_preserves_dynamic_prefix_and_pixels() {
        let resource = include_bytes!("../tests/fixtures/static/ezip-fixed-tail.bin");
        let input = &resource[20..resource.len() - 4];
        // The hardware decoded 107425 bytes before rejecting BTYPE=1 here.
        let tail = 208623;
        let block_type = |data: &[u8]| {
            let mut reader = BitReader::new(data);
            reader.bit_position = tail + 1;
            reader.read_bits(2).unwrap()
        };
        assert_eq!(block_type(input), 1);
        let output = dynamic_blocks(input).unwrap();
        assert_dynamic_only(&output);
        assert_eq!(block_type(&output), 2);
        assert_eq!(&output[..tail / 8], &input[..tail / 8]);
        assert_eq!(inflate(&output), inflate(input));
        assert_eq!(inflate(&output).len(), 192 * 192 * 3);
        assert_eq!(dynamic_blocks(&output).unwrap(), output);
    }

    #[test]
    fn fixed_blocks_cover_every_literal_and_empty_input() {
        for data in [vec![], (0..=255).collect(), vec![255; 400]] {
            let mut input = BitWriter::default();
            fixed(&mut input, true, &data);
            let output = dynamic_blocks(&input.bytes).unwrap();
            assert_dynamic_only(&output);
            assert_eq!((output[0] >> 1) & 3, 2);
            assert_eq!(inflate(&output), data);
        }
    }

    #[test]
    fn stored_block_between_replacements_preserves_pixels() {
        let mut input = BitWriter::default();
        fixed(&mut input, false, b"first");
        input.write(0, 1);
        input.write(0, 2);
        input.align();
        for b in [3, 0, 252, 255, b'm', b'i', b'd'] {
            input.write(b as usize, 8);
        }
        fixed(&mut input, true, b"last");
        let output = dynamic_blocks(&input.bytes).unwrap();
        assert_dynamic_only(&output);
        assert_eq!(inflate(&input.bytes), b"firstmidlast");
        assert_eq!(inflate(&output), b"firstmidlast");
        assert_eq!(dynamic_blocks(&output).unwrap(), output);
    }

    #[test]
    fn replacement_preserves_all_length_and_distance_codes() {
        let mut input = BitWriter::default();
        input.write(0, 1);
        input.write(0, 2);
        input.align();
        for byte in [0, 128, 255, 127] {
            input.write(byte, 8);
        }
        for _ in 0..32768 {
            input.write(0, 8);
        }
        input.write(1, 1);
        input.write(1, 2);
        let lit = Codes::new(&fixed_lengths());
        let dist = Codes::new(&[5; 32]);
        for (symbol, &distance_extra) in DISTANCE_EXTRA.iter().enumerate() {
            let length = symbol % 29;
            lit.write(&mut input, 257 + length);
            input.write((1 << LENGTH_EXTRA[length]) - 1, LENGTH_EXTRA[length]);
            dist.write(&mut input, symbol);
            input.write((1 << distance_extra) - 1, distance_extra);
        }
        lit.write(&mut input, 256);
        let expected = inflate(&input.bytes);
        assert!(expected.len() > 32768 && expected.iter().all(|&b| b == 0));
        let output = dynamic_blocks(&input.bytes).unwrap();
        assert_dynamic_only(&output);
        assert_eq!(inflate(&output), expected);
        assert_eq!(dynamic_blocks(&output).unwrap(), output);
    }

    #[test]
    fn dynamic_block_after_replacement_keeps_its_matches() {
        let resource = include_bytes!("../tests/fixtures/static/ezip-fixed-tail.bin");
        let raw = &resource[20..resource.len() - 4];
        let mut input = BitWriter::default();
        fixed(&mut input, false, b"prefix");
        input.copy(raw, 0, raw.len() * 8);
        let output = dynamic_blocks(&input.bytes).unwrap();
        assert_dynamic_only(&output);
        assert_eq!(
            inflate(&output),
            [b"prefix".to_vec(), inflate(raw)].concat()
        );
    }

    #[test]
    fn rejects_truncated_and_reserved_blocks() {
        for bytes in [&[][..], &[3][..], &[7][..], &[0, 1, 0, 0, 0][..]] {
            assert!(dynamic_blocks(bytes).is_err());
        }
    }
}
