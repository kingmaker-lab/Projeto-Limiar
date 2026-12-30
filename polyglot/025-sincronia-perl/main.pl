use strict;
use warnings;
use FindBin;
use lib $FindBin::Bin;
use Timeline qw(retime);

my $usage = 'Uso: perl main.pl [--resequence] OFFSET_MS [NUMERADOR DENOMINADOR] < entrada.srt';
if (@ARGV == 1 && $ARGV[0] eq '--help') { print "$usage\n"; exit 0; }
if (@ARGV == 1 && $ARGV[0] eq '--version') { print "sincronia 1.1.0\n"; exit 0; }
my $resequence = @ARGV && $ARGV[0] eq '--resequence';
shift @ARGV if $resequence;
if (@ARGV != 1 && @ARGV != 3) { warn "$usage\n"; exit 1; }
my ($offset, $numerator, $denominator) = @ARGV;
binmode STDIN, ':raw';
binmode STDOUT, ':raw';
eval { retime(\*STDIN, \*STDOUT, $offset, $numerator // 1, $denominator // 1, $resequence); 1 } or do {
    warn $@;
    exit 1;
};
close STDOUT or do { warn "cannot close output: $!\n"; exit 3; };
