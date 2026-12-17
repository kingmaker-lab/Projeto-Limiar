require 'json'
require_relative 'ledger'

case ARGV
when ['--help'] then puts 'Uso: ruby main.rb [--json] [arquivo.csv|-]'; exit
when ['--version'] then puts 'balanca 1.1.0'; exit
end
json = ARGV.first == '--json'
ARGV.shift if json
begin
  raise ArgumentError, 'expected one input file or stdin' if ARGV.length > 1 || ARGV.first&.start_with?('--')
  path = ARGV.first
  report = if path && path != '-'
             File.open(path, 'r:bom|utf-8') { |input| Ledger.reconcile(input) }
           else
             Ledger.reconcile($stdin)
           end
  puts JSON.pretty_generate(report)
rescue Ledger::Imbalance => error
  puts JSON.generate(error: 'unbalanced', transactions: error.transactions) if json
  warn error.message
  exit 2
rescue ArgumentError, CSV::MalformedCSVError => error
  warn error.message
  exit 1
rescue SystemCallError, IOError => error
  warn error.message
  exit 3
end
