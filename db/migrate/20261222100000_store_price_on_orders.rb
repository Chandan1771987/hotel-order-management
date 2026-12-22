class StorePriceOnOrders < ActiveRecord::Migration[6.0]
  class MenuItem < ActiveRecord::Base
    self.table_name = 'menu_items'
  end

  def up
    MenuItem.reset_column_information
    MenuItem.find_each do |item|
      item.update_columns(price: item.price.to_s.delete(',')[/\d+(\.\d+)?/] || '0')
    end
    change_column :menu_items, :price, :decimal, precision: 10, scale: 2, null: false, default: 0

    add_column :orders, :unit_price, :decimal, precision: 10, scale: 2, null: false, default: 0
    execute <<~SQL
      UPDATE orders INNER JOIN menu_items ON menu_items.id = orders.menu_item_id
      SET orders.unit_price = menu_items.price
    SQL
    add_index :orders, :created_at
    add_index :orders, :menu_item_id
  end

  def down
    remove_index :orders, :menu_item_id
    remove_index :orders, :created_at
    remove_column :orders, :unit_price
    change_column :menu_items, :price, :string, null: true, default: nil
  end
end
