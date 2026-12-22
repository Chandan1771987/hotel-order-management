require 'test_helper'

class SalesReportTest < ActiveSupport::TestCase
  setup do
    @day = Date.new(2026, 3, 10)
    @item = create_menu_item(price: '60.50')
  end

  def at(hour, day = @day)
    day.in_time_zone.change(hour: hour)
  end

  test 'totals leave out cancelled orders and split paid from unpaid' do
    create_order(menu_item: @item, quantity: 2, created_at: at(9), payment_status: 'paid')
    create_order(menu_item: @item, quantity: 1, created_at: at(10))
    create_order(menu_item: @item, quantity: 5, created_at: at(11)).move_to(Order::CANCELLED)

    summary = SalesReport.for_day(@day).summary
    assert_equal [2, 3], [summary.orders, summary.items]
    assert_equal BigDecimal('181.5'), summary.sales
    assert_equal BigDecimal('121'), summary.collected
    assert_equal BigDecimal('60.5'), summary.outstanding
    assert_equal BigDecimal('90.75'), summary.average_order
  end

  test 'a duplicate payment record does not double the sale' do
    order = create_order(menu_item: @item, created_at: at(9), payment_status: 'paid')
    OrderPaymentInfo.new(order: order, status: 'paid').save!(validate: false)
    assert_equal BigDecimal('60.5'), SalesReport.for_day(@day).summary.collected
  end

  test 'days follow the hotel time zone' do
    create_order(menu_item: @item, created_at: at(0))
    create_order(menu_item: @item, created_at: at(23))
    assert_equal 2, SalesReport.for_day(@day).summary.orders
    assert_equal 0, SalesReport.for_day(@day - 1).summary.orders
  end

  test 'previous covers the same number of days just before' do
    previous = SalesReport.new(from: @day, to: @day + 6).previous
    assert_equal [@day - 7, @day - 1], [previous.from, previous.to]
  end

  test 'a day without orders is all zeros' do
    assert_equal [0, 0, 0, 0], SalesReport.for_day(@day).summary.to_a
  end
end
