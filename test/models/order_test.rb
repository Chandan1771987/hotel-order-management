require 'test_helper'

class OrderTest < ActiveSupport::TestCase
  test 'keeps the price it was sold at when the menu price changes' do
    item = create_menu_item(price: '60.50')
    order = create_order(menu_item: item, quantity: 2)
    item.update!(price: 80)
    order.update!(quantity: 3)
    assert_equal BigDecimal('181.5'), Order.find(order.id).price
  end

  test 'takes the new price when the item is swapped' do
    order = create_order
    order.update!(menu_item: create_menu_item(name: 'Thali', price: 150))
    assert_equal 150, order.reload.price
  end

  test 'an invalid order leaves no customer behind' do
    assert_no_difference ['Order.count', 'CustomerInfo.count'] do
      order = Order.create_order(params: { quantity: 0, name: 'Asha' }.with_indifferent_access)
      assert order.errors.key?(:quantity)
      assert order.errors.key?(:menu_item)
    end
  end

  test 'only available items can be ordered, but existing orders stay editable' do
    order = create_order
    order.menu_item.update!(available: false)
    assert order.reload.update(quantity: 5)
    assert_not Order.new(menu_item: order.menu_item, quantity: 1).valid?
  end

  test 'moves through each status in order' do
    order = create_order
    assert_not order.move_to(Order::COMPLETED)
    [Order::PREPARING, Order::READY, Order::COMPLETED].each { |status| assert order.move_to(status) }
    assert_not order.move_to(Order::CANCELLED)
    assert_equal Order::COMPLETED, order.reload.status
  end
end
