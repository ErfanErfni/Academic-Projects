
<?php

// دریافت مختصات چهارگانه از URL
$x1 = $_GET['x1'] ?? null;
$y1 = $_GET['y1'] ?? null;
$x2 = $_GET['x2'] ?? null;
$y2 = $_GET['y2'] ?? null;

// بررسی صحت ورودی‌ها
$coordinates = [$x1, $y1, $x2, $y2];

foreach ($coordinates as $coordinate) {
    if ($coordinate === null || $coordinate === '' || !is_numeric($coordinate)) {
        http_response_code(400);
        exit("Error: Please enter four valid coordinates.");
    }
}

// تبدیل مختصات به عدد
$x1 = (float) $x1;
$y1 = (float) $y1;
$x2 = (float) $x2;
$y2 = (float) $y2;

// محاسبه فاصله اقلیدسی دو نقطه
$distance = sqrt(
    pow($x2 - $x1, 2) +
    pow($y2 - $y1, 2)
);

// نمایش نتیجه
echo "Point A: ($x1, $y1)\n";
echo "Point B: ($x2, $y2)\n";
echo "Distance: " . round($distance, 4);
?>
