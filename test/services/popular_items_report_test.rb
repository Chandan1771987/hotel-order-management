require 'test_helper'

class PopularItemsReportTest < ActiveSupport::TestCase
  setup do
    @from = Date.new(2026, 3, 8)
    @report = PopularItemsReport.new(SalesReport.new(from: @from, to: @from + 6))
  end

  def item(name, attributes = {})
    create_menu_item({ name: name, created_at: Time.zone.local(2026, 1, 1) }.merge(attributes))
  end

  def sell(item, now:, before: 0)
    create_order(menu_item: item, quantity: now, created_at: @from.in_time_zone + 1.day) if now.positive?
    create_order(menu_item: item, quantity: before, created_at: @from.in_time_zone - 1.day) if before.positive?
  end

  def names(rows)
    rows.map { |row| row.item.name }
  end

  test 'ranks by quantity sold' do
    sell item('Idli'), now: 3
    sell item('Dosa'), now: 9
    item('Vada')
    assert_equal %w[Dosa Idli], names(@report.sold)
    assert_equal 540, @report.sold.first.sales
  end

  test 'sorts items into growing, slipping and not selling' do
    sell item('Dosa'), now: 10, before: 5
    sell item('Thali'), now: 6
    sell item('Idli'), now: 4, before: 10
    sell item('Steady'), now: 10, before: 9
    sell item('Tiny'), now: 2, before: 1
    item('Vada')
    item('Hidden', available: false)
    item('Brand new', created_at: @from.in_time_zone + 3.days)

    assert_equal %w[Dosa Thali], names(@report.growing)
    assert_equal %w[Idli], names(@report.slipping)
    assert_equal %w[Vada], names(@report.not_selling)
  end

  test 'cancelled orders do not count' do
    dosa = item('Dosa')
    sell dosa, now: 9
    Order.last.move_to(Order::CANCELLED)
    assert_empty @report.sold
  end
end
