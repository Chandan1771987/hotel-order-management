require 'test_helper'

class MenuItemsControllerTest < ActionDispatch::IntegrationTest
  setup { sign_in create_user }

  test 'rejects a price that is not a number' do
    assert_no_difference 'MenuItem.count' do
      post menu_items_path, params: { menu_item: { name: 'Dosa', price: 'sixty' } }
    end
    assert_select '.negative.message', /Price is not a number/
  end

  test 'keeps an item that has orders' do
    item = create_order.menu_item
    assert_no_difference('MenuItem.count') { delete menu_item_path(item) }
    follow_redirect!
    assert_select '.negative.message', /Cannot delete/
  end

  test 'searches by name as json' do
    create_menu_item(name: 'Idli')
    create_menu_item(name: 'Vada')
    get menu_items_path(format: :json, name: 'idl')
    assert_equal ['Idli'], JSON.parse(response.body)['items'].map { |item| item['text'] }
  end

  test 'filters by category' do
    create_menu_item(name: 'Idli', category: 'Breakfast')
    create_menu_item(name: 'Thali', category: 'Lunch')
    get menu_items_path(category: 'Lunch')
    assert_select 'td', 'Thali'
    assert_select 'td', { text: 'Idli', count: 0 }
  end

  test 'order search leaves out unavailable items' do
    create_menu_item(name: 'Idli', available: false)
    get menu_items_path(format: :json)
    assert_empty JSON.parse(response.body)['items']
  end
end
