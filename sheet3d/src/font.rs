//! 3x5 digits for numbering panels.
use crate::img::Img;

const DIGITS: [[u8; 5]; 10] = [
    [7, 5, 5, 5, 7], [2, 6, 2, 2, 7], [7, 1, 7, 4, 7], [7, 1, 7, 1, 7], [5, 5, 7, 1, 1],
    [7, 4, 7, 1, 7], [7, 4, 7, 5, 7], [7, 1, 1, 1, 1], [7, 5, 7, 5, 7], [7, 5, 7, 1, 7],
];

pub fn draw_number(img: &mut Img, x0: usize, y0: usize, n: usize, s: usize) {
    let text = n.to_string();
    let w = text.len() * 4 * s + s;
    for y in y0..(y0 + 7 * s).min(img.h) {
        for x in x0..(x0 + w).min(img.w) {
            img.px[y * img.w + x] = [200, 20, 20];
        }
    }
    for (i, ch) in text.bytes().enumerate() {
        let g = DIGITS[(ch - b'0') as usize];
        for (row, bits) in g.iter().enumerate() {
            for col in 0..3 {
                if bits & (4 >> col) != 0 {
                    for dy in 0..s {
                        for dx in 0..s {
                            let x = x0 + s + i * 4 * s + col * s + dx;
                            let y = y0 + s + row * s + dy;
                            if x < img.w && y < img.h {
                                img.px[y * img.w + x] = [255, 255, 255];
                            }
                        }
                    }
                }
            }
        }
    }
}
